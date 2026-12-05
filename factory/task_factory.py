#!/usr/bin/env python3
"""Coding Task Factory for pallets/click (Harbor 0.25 task packages).

Stages (each is a gate; a task that fails any gate is dropped and logged):
  1 analyze   pin base commit, prove the suite is green, record the regression list
  2 propose   a provider returns feature proposals (replay | openai-compatible LLM)
  3 realize   apply the proposal's edits to a fresh checkout, run the new tests
  4 validate  new tests fail on base (fail_to_pass), pass with solution, no regressions
  5 variation reject near-duplicate tasks (token overlap, touched symbols)
  6 mutation  break the solution line by line; the new tests must catch the mutants
  7 package   emit a Harbor task folder per surviving proposal

Usage:  python task_factory.py --repo ../click-src --base 8.5.1 --out ../out [--provider replay]
"""
from __future__ import annotations
import argparse, ast, json, os, re, shutil, subprocess, sys, tempfile, textwrap, time
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_URL = "https://github.com/pallets/click"


def sh(cmd, cwd=None, check=True, env=None, timeout=900):
    r = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True, env=env, timeout=timeout)
    if check and r.returncode:
        raise RuntimeError(f"{cmd}\n{r.stdout}\n{r.stderr}")
    return r


def log(msg):
    print(f"[factory] {msg}", flush=True)


# ---------------------------------------------------------------- checkout/test
class Workdir:
    """Throwaway checkout of the repo at base_commit with its own venv-free pytest run."""

    def __init__(self, repo: Path, commit: str, root: Path, name: str):
        self.path = root / name
        if self.path.exists():
            shutil.rmtree(self.path)
        sh(["git", "clone", "-q", "--shared", str(repo), str(self.path)])
        sh(["git", "checkout", "-q", commit], cwd=self.path)

    def apply_edits(self, edits):
        for e in edits:
            f = self.path / e["file"]
            text = f.read_text()
            if text.count(e["old"]) != 1:
                raise ValueError(f"edit anchor must match exactly once in {e['file']}: {e['old'][:60]!r} (found {text.count(e['old'])})")
            f.write_text(text.replace(e["old"], e["new"]))

    def diff(self) -> str:
        return sh(["git", "diff", "--no-color"], cwd=self.path).stdout

    def pytest(self, targets=(), extra=()):
        xml = self.path / ".junit.xml"
        if xml.exists():
            xml.unlink()
        env = dict(os.environ, PYTHONPATH=str(self.path / "src"), PYTHONDONTWRITEBYTECODE="1")
        sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={xml}", *extra, *targets], cwd=self.path, check=False, env=env)
        return parse_junit(xml)


def parse_junit(xml: Path) -> dict[str, str]:
    out = {}
    if not xml.exists():
        return out
    for tc in ET.parse(xml).getroot().iter("testcase"):
        tid = f"{tc.get('classname')}::{tc.get('name')}"
        status = "passed"
        for ch in tc:
            if ch.tag in ("failure", "error"):
                status = "failed"
            elif ch.tag == "skipped":
                status = "skipped"
        out[tid] = status
    return out


# ---------------------------------------------------------------- stage 1
def analyze(repo: Path, base: str, work: Path):
    commit = sh(["git", "rev-parse", f"{base}^{{commit}}"], cwd=repo).stdout.strip()
    assert re.fullmatch(r"[0-9a-f]{40}", commit)
    wd = Workdir(repo, commit, work, "baseline")
    res = wd.pytest(["tests"])
    p2p = sorted(k for k, v in res.items() if v == "passed")
    bad = [k for k, v in res.items() if v == "failed"]
    if bad:
        raise SystemExit(f"base commit is not green: {bad[:5]}")
    log(f"base {commit[:10]} green: {len(p2p)} passing tests recorded as pass_to_pass")
    return commit, p2p


# ---------------------------------------------------------------- stage 2
def load_replay(path: Path):
    props = []
    for d in sorted(path.iterdir()):
        if (d / "feature.json").exists():
            p = json.loads((d / "feature.json").read_text())
            p["test_file"] = (d / "test_feature.py").read_text()
            props.append(p)
    return props


def llm_propose(n: int, seams: str):  # pragma: no cover - needs network + key, not exercised in the sample run
    """OpenAI-compatible chat call. Set FACTORY_BASE_URL, FACTORY_API_KEY, FACTORY_MODEL.
    The model must return JSON: [{id,title,instruction,edits:[{file,old,new}],test_file}].
    Same schema as proposals/ so every downstream gate is identical."""
    import urllib.request
    url = os.environ["FACTORY_BASE_URL"].rstrip("/") + "/chat/completions"
    prompt = (f"Propose {n} NEW, behaviourally distinct feature-development tasks for pallets/click (no bug fixes, "
              f"must not exist upstream). Return only JSON in the documented schema. Code seams:\n{seams}")
    body = json.dumps({"model": os.environ["FACTORY_MODEL"], "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(url, body, {"Authorization": "Bearer " + os.environ["FACTORY_API_KEY"], "Content-Type": "application/json"})
    txt = json.load(urllib.request.urlopen(req, timeout=300))["choices"][0]["message"]["content"]
    return json.loads(txt[txt.index("["): txt.rindex("]") + 1])


def seam_summary(repo: Path, commit: str) -> str:
    """Cheap static map of extension points so an LLM provider has grounding."""
    out = []
    for f in ("src/click/types.py", "src/click/core.py", "src/click/termui.py", "src/click/utils.py"):
        src = sh(["git", "show", f"{commit}:{f}"], cwd=repo).stdout
        tree = ast.parse(src)
        names = [f"class {n.name}" for n in tree.body if isinstance(n, ast.ClassDef)] + [f"def {n.name}" for n in tree.body if isinstance(n, ast.FunctionDef)]
        out.append(f"{f}: " + ", ".join(names[:40]))
    return "\n".join(out)


# ---------------------------------------------------------------- stage 3/4
def realize(repo, commit, work, p2p, prop):
    wd = Workdir(repo, commit, work, "t-" + prop["id"])
    tfile = f"tests/test_{prop['id'].replace('-', '_')}.py"

    # fail_to_pass: new tests against the UNMODIFIED repo must not pass
    (wd.path / tfile).write_text(prop["test_file"])
    before = wd.pytest([tfile])
    wd.apply_edits(prop["edits"])
    after = wd.pytest([tfile])
    f2p = sorted(k for k, v in after.items() if v == "passed" and before.get(k, "failed") != "passed")
    not_passing = [k for k, v in after.items() if v != "passed"]
    if not_passing:
        raise ValueError(f"reference solution fails its own tests: {not_passing[:5]}")
    if not f2p:
        raise ValueError("no test flips from fail to pass")
    full = wd.pytest(["tests"])
    regress = [k for k in p2p if full.get(k) != "passed"]
    if regress:
        raise ValueError(f"solution breaks {len(regress)} existing tests, e.g. {regress[:3]}")
    patch = wd.diff()
    (wd.path / tfile).unlink()
    return {"workdir": wd, "tfile": tfile, "f2p": f2p, "patch": patch, "n_before_pass": sum(v == "passed" for v in before.values())}


# ---------------------------------------------------------------- stage 5
def tokens(s):
    return set(re.findall(r"[a-z_]{4,}", s.lower()))


COMMON = {"convert", "__init__", "__repr__", "decorator"}


def symbols(patch):
    added = set(re.findall(r"^\+\s*(?:class|def)\s+(\w+)", patch, re.M))
    removed = set(re.findall(r"^-\s*(?:class|def)\s+(\w+)", patch, re.M))
    # anchors that merely appear re-added in the hunk are not new symbols
    context = set(re.findall(r"^ \s*(?:class|def)\s+(\w+)", patch, re.M))
    return {x for x in added - removed - COMMON if x not in context and not re.search(rf"^[ -]\s*(?:class|def)\s+{x}\b", patch, re.M)}


def variation_gate(done, cand):
    for d in done:
        jac = len(tokens(d["instruction"]) & tokens(cand["instruction"])) / max(1, len(tokens(d["instruction"]) | tokens(cand["instruction"])))
        shared_sym = symbols(d["patch"]) & symbols(cand["patch"])
        if jac > 0.5 or shared_sym:
            raise ValueError(f"too similar to {d['id']} (jaccard={jac:.2f}, shared symbols={sorted(shared_sym)})")
    return True


# ---------------------------------------------------------------- stage 6
MUTATORS = [
    (r"\b>=\b", "<"), (r"\b<=\b", ">"), (r" == ", " != "), (r" != ", " == "), (r"\bTrue\b", "False"),
    (r"\bFalse\b", "True"), (r"\bnot ", ""), (r" and ", " or "), (r" or ", " and "), (r"\b1000\b", "999"),
    (r"\b1024\b", "1000"), (r"\[0\]", "[-1]"), (r" \+= ", " -= "), (r"\+ 1\b", "+ 2"), (r" < ", " <= "),
    (r" > ", " >= "), (r"\bis None\b", "is not None"), (r"\bis not None\b", "is None"), (r" - 1\b", " + 1"),
    (r"\breturn (?!None\b)\S.*$", "return None"),
    (r"^(\s*)(raise|continue|break)\b.*$", r"\1pass"),
]


def _valid_python(path) -> bool:
    try:
        compile(path.read_text(), str(path), "exec")
        return True
    except SyntaxError:
        return False


def mutation_test(wd: Workdir, tfile: str, prop, limit=60):
    """Apply every applicable mutator to each added line (one mutant at a time) and require the new
    tests to fail. Mutants that do not compile are discarded, not counted as kills."""
    added = []  # (file, line, contiguous added block that contains it)
    cur = None
    block = []

    def flush():
        for ln in block:
            added.append((cur, ln, "\n".join(block)))
        block.clear()

    for line in wd.diff().splitlines():
        if line.startswith("+") and not line.startswith("+++") and cur and cur.endswith(".py"):
            block.append(line[1:])
            continue
        flush()
        if line.startswith("+++ b/"):
            cur = line[6:]
    flush()
    killed = total = invalid = 0
    survivors = []
    (wd.path / tfile).write_text(prop["test_file"])  # the feature tests must be present while mutating
    if not any(v == "passed" for v in wd.pytest([tfile]).values()):
        raise RuntimeError("mutation run: feature tests did not pass on the unmutated solution")
    for fname, text, blk in added:
        if text.strip().startswith(("#", ":", '"""', "'''")) or '"' in text and "fail(" in text:
            continue
        for pat, rep in MUTATORS:
            if total >= limit or not re.search(pat, text, flags=re.M):
                continue
            f = wd.path / fname
            orig = f.read_text()
            m = re.search(pat, text, flags=re.M)
            if m.group(0).strip() and text[: m.start()].count('"') % 2:  # inside a string literal
                continue
            mutated_line = re.sub(pat, rep, text, count=1, flags=re.M)
            at = orig.find(blk)
            if at < 0 or mutated_line == text:
                continue
            at += blk.index(text)  # mutate the added line itself, not an identical line elsewhere
            f.write_text(orig[:at] + mutated_line + orig[at + len(text):])
            if not _valid_python(f):
                f.write_text(orig)
                invalid += 1
                continue
            res = wd.pytest([tfile], extra=["-x"])
            f.write_text(orig)
            total += 1
            if not res:  # tests did not run at all: not evidence of anything
                total -= 1
                invalid += 1
            elif any(v == "failed" for v in res.values()):
                killed += 1
            else:
                survivors.append(f"{fname}: {text.strip()} -> {mutated_line.strip()}")
    (wd.path / tfile).unlink()
    return {"mutants": total, "killed": killed, "invalid_discarded": invalid,
            "score": round(killed / total, 3) if total else None, "survivors": survivors}


# ---------------------------------------------------------------- stage 7
DOCKERFILE = """FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git patch && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN git clone https://github.com/pallets/click /app \\
 && git checkout {commit} \\
 && git config user.email t@t && git config user.name t \\
 && pip install --no-cache-dir -e . pytest==8.4.1
"""

TASK_TOML = """schema_version = "1.4"
artifacts = []

[task]
name = "naman/click-{id}"
description = "{title}"

[metadata]
repository = "{repo_url}"
base_commit = "{commit}"
repo_license = "BSD-3-Clause"
task_license = "BSD-3-Clause"
language = "python"
test_runner = "pytest"
difficulty = "{difficulty}"
category = "feature-development"
generator = "innodata-task-factory"

[verifier]
timeout_sec = 900.0
environment_mode = "shared"
collect = []

[verifier.env]

[agent]
timeout_sec = 1800.0

[environment]
network_mode = "public"
build_timeout_sec = 900.0
os = "linux"
mcp_servers = []

[environment.env]

[solution.env]
"""

TEST_SH = """#!/bin/bash
# Runs inside /app (repo at base_commit). Writes the Harbor reward.
mkdir -p /logs/verifier
cd /app
cp /tests/{tfile_name} tests/{tfile_name}
python -m pytest -q -p no:cacheprovider --ignore=tests/test_utils/test_echo_via_pager.py --junitxml=/tmp/junit.xml tests >/logs/verifier/pytest.log 2>&1
python /tests/grade.py /tmp/junit.xml /tests/fail_to_pass.json /tests/pass_to_pass.json > /logs/verifier/reward.txt
cat /logs/verifier/reward.txt
"""

GRADE_PY = '''import json, sys
import xml.etree.ElementTree as ET

xml, f2p_path, p2p_path = sys.argv[1:4]
status = {}
for tc in ET.parse(xml).getroot().iter("testcase"):
    s = "passed"
    for ch in tc:
        if ch.tag in ("failure", "error"):
            s = "failed"
        elif ch.tag == "skipped":
            s = "skipped"
    status[f"{tc.get('classname')}::{tc.get('name')}"] = s
f2p = json.load(open(f2p_path))
p2p = json.load(open(p2p_path))
# any regression -> 0.0; otherwise share of passing feature tests
bad = [t for t in p2p if status.get(t) == "failed"]
print("regressions:", bad[:5], file=sys.stderr)
if bad:
    print("0.0")
else:
    print(round(sum(status.get(t) == "passed" for t in f2p) / len(f2p), 4))
'''


def package(out: Path, commit, prop, r, p2p, mut):
    d = out / "tasks" / f"click-{prop['id']}"
    if d.exists():
        shutil.rmtree(d)
    for sub in ("environment", "solution", "tests"):
        (d / sub).mkdir(parents=True)
    (d / "instruction.md").write_text(prop["instruction"])
    (d / "environment" / "Dockerfile").write_text(DOCKERFILE.format(commit=commit))
    (d / "solution" / "solution.patch").write_text(r["patch"])
    (d / "solution" / "solve.sh").write_text("#!/bin/bash\nset -e\ncd /app\ngit apply /solution/solution.patch\n")
    tname = Path(r["tfile"]).name
    (d / "tests" / tname).write_text(prop["test_file"])
    (d / "tests" / "fail_to_pass.json").write_text(json.dumps(r["f2p"], indent=1))
    (d / "tests" / "pass_to_pass.json").write_text(json.dumps(p2p, indent=1))
    (d / "tests" / "grade.py").write_text(GRADE_PY)
    (d / "tests" / "test.sh").write_text(TEST_SH.format(tfile_name=tname))
    diff = "easy" if len(r["patch"].splitlines()) < 80 else "medium"
    (d / "task.toml").write_text(TASK_TOML.format(id=prop["id"], title=prop["title"], repo_url=REPO_URL, commit=commit, difficulty=diff))
    for s in ("solve.sh",):
        os.chmod(d / "solution" / s, 0o755)
    os.chmod(d / "tests" / "test.sh", 0o755)
    (d / "factory_report.json").write_text(json.dumps({"fail_to_pass": len(r["f2p"]), "pass_to_pass": len(p2p), "patch_lines": len(r["patch"].splitlines()), "mutation": mut}, indent=1))
    return d


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--base", default="8.5.1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--provider", default="replay", choices=["replay", "llm"])
    ap.add_argument("--proposals", default=str(HERE / "proposals"))
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--no-mutation", action="store_true")
    a = ap.parse_args()
    repo, out = Path(a.repo).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="factory-"))
    t0 = time.time()
    commit, p2p = analyze(repo, a.base, work)
    props = load_replay(Path(a.proposals)) if a.provider == "replay" else llm_propose(a.n + 2, seam_summary(repo, commit))
    log(f"{len(props)} proposals from provider={a.provider}")
    accepted, rejected, summary = [], [], []
    for prop in props:
        if len(accepted) >= a.n:
            break
        try:
            r = realize(repo, commit, work, p2p, prop)
            r.update(id=prop["id"], instruction=prop["instruction"])
            variation_gate(accepted, r)
            mut = {"skipped": True} if a.no_mutation else mutation_test(r["workdir"], r["tfile"], prop)
            if mut.get("score") is not None and mut["score"] < 0.7:
                raise ValueError(f"weak tests: mutation score {mut['score']} {mut['survivors'][:2]}")
            d = package(out, commit, prop, r, p2p, mut)
            accepted.append(r)
            summary.append({"id": prop["id"], "f2p": len(r["f2p"]), "mutation": mut, "dir": str(d)})
            log(f"ACCEPT {prop['id']}: f2p={len(r['f2p'])} mutation={mut.get('killed')}/{mut.get('mutants')}")
        except Exception as e:  # gate failure: record and continue
            rejected.append({"id": prop.get("id"), "reason": str(e)[:400]})
            log(f"REJECT {prop.get('id')}: {str(e)[:200]}")
    (out / "run_report.json").write_text(json.dumps({"base_commit": commit, "provider": a.provider, "accepted": summary, "rejected": rejected, "seconds": round(time.time() - t0, 1)}, indent=1))
    log(f"done: {len(accepted)} accepted, {len(rejected)} rejected, {time.time()-t0:.0f}s")
    sys.exit(0 if len(accepted) >= a.n else 2)


if __name__ == "__main__":
    main()
