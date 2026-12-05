#!/usr/bin/env python3
"""Docker-free stand-in for `harbor run -a nop` / `-a oracle`: same grading script, same files,
run in a throwaway checkout. Real Harbor results are the authority; this is a pre-flight."""
import json, subprocess, sys, shutil, tempfile, os
from pathlib import Path
repo, tasks = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
res = {}
for t in sorted(tasks.iterdir()):
    if not (t / "task.toml").exists():
        continue
    commit = [l for l in (t / "task.toml").read_text().splitlines() if l.startswith("base_commit")][0].split('"')[1]
    row = {}
    for agent in ("nop", "oracle"):
        w = Path(tempfile.mkdtemp()) / "app"
        subprocess.run(["git", "clone", "-q", "--shared", str(repo), str(w)], check=True)
        subprocess.run(["git", "checkout", "-q", commit], cwd=w, check=True, capture_output=True)
        if agent == "oracle":
            subprocess.run(["git", "apply", str(t / "solution/solution.patch")], cwd=w, check=True)
        tf = [p for p in (t / "tests").glob("test_*.py")][0]
        shutil.copy(tf, w / "tests" / tf.name)
        env = dict(os.environ, PYTHONPATH=str(w / "src"))
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml=/tmp/j.xml", "tests"], cwd=w, env=env, capture_output=True)
        r = subprocess.run([sys.executable, str(t / "tests/grade.py"), "/tmp/j.xml", str(t / "tests/fail_to_pass.json"), str(t / "tests/pass_to_pass.json")], capture_output=True, text=True)
        row[agent] = float(r.stdout.strip())
    row["ok"] = row["nop"] == 0.0 and row["oracle"] == 1.0
    res[t.name] = row
    print(t.name, row, flush=True)
json.dump(res, open(tasks.parent / "validation_local.json", "w"), indent=1)
sys.exit(0 if all(r["ok"] for r in res.values()) else 1)
