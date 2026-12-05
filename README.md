# Click Task Factory (Innodata AI Hackathon, Track 1)

An automated pipeline that reads a local clone of `pallets/click` at a pinned release and produces
Harbor 0.25.x task packages for new feature-development work. Nothing about the five sample tasks is
copied between runs: every task passes the same gates.

## Run it

```bash
python3 -m venv .venv && . .venv/bin/activate        # Python 3.12 (Harbor needs >=3.12)
pip install "harbor==0.25.*" pytest
git clone https://github.com/pallets/click click-src && git -C click-src checkout 8.5.1
pip install -e click-src
python factory/task_factory.py --repo click-src --base 8.5.1 --out out         # replay provider
python factory/validate_local.py click-src out/tasks                            # Docker-free pre-flight
harbor run -p out/tasks/click-bytesize-param-type -a nop    -k 1 -o jobs --no-delete -y   # expect reward 0.0
harbor run -p out/tasks/click-bytesize-param-type -a oracle -k 1 -o jobs --no-delete -y   # expect reward 1.0
```

Base commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (tag 8.5.1). Recorded in each `task.toml` as `base_commit`.

## Stages

| # | Stage | Gate |
|---|-------|------|
| 1 | analyze | base commit must be green; all passing test ids become `pass_to_pass.json` |
| 2 | propose | provider returns `{id, instruction, edits, test_file}`. `replay` reads `factory/proposals/`; `llm` calls any OpenAI-compatible endpoint (`FACTORY_BASE_URL`, `FACTORY_API_KEY`, `FACTORY_MODEL`) |
| 3 | realize | edit anchors must match exactly once in a fresh checkout |
| 4 | validate | new tests fail on the base, all pass with the solution, none of the existing tests regress |
| 5 | variation | rejects a task whose instruction overlaps another by Jaccard > 0.5 or that adds the same new symbols |
| 6 | mutation | mutates each added Python line of the solution (comparison/boolean operators, constants, `is None`, return values, `raise`/`continue`/`break` removal; string literals and docstrings are skipped). Mutants that do not compile are discarded. At least 70% of the rest must be caught by the new tests |
| 7 | package | writes `instruction.md`, `solution/`, `tests/` (with `fail_to_pass.json`, `pass_to_pass.json`, `grade.py`, `test.sh`), `environment/Dockerfile`, `task.toml` |

Reward follows the spec: any regression gives 0.0, otherwise the share of passing feature tests.

## Honesty notes

- Mutation scores: an earlier revision of the mutation stage deleted the feature test file before mutating, so every mutant looked "killed" and the reported 100% was meaningless. Fixed in this revision (tests are restored and must pass unmutated; a mutant only counts as killed if a test actually fails; the mutated line is the added one, not a look-alike elsewhere in the file). The corrected run found survivors, the tests were strengthened, and the current numbers are in `run_report.json` (71 mutants, all killed after the test additions; counts per task in each `factory_report.json`).

- The five sample proposals in `factory/proposals/` were written by an AI coding agent and recorded, then replayed. The `llm` provider uses the same schema but was not exercised in the sample run.
- `validate_local.py` is a Docker-free stand-in. Harbor results in `validation/` are the authority.

## Demo assets

- `demo.mp4`: narrated walkthrough of the deck. Narration is synthetic, generated with Sarvam AI text-to-speech (Bulbul v3). Slides rendered from HTML with headless Chromium; video assembled with ffmpeg.
- `deck.pdf`: the same eight slides as a PDF.
