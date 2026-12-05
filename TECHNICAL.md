# Technical explanation

**Problem.** Generate realistic, repeatable feature-development tasks from an existing repo, with reference solutions and tests that agents can be graded on.

**Repo choice.** pallets/click at 8.5.1: pure Python, fast pytest suite (2,434 passing tests in about 3 seconds), stable public API, easy to build in a slim Docker image.

**Design.** The factory separates proposing from proving. A provider proposes a feature as data (instruction, source edits, tests). Everything after that is deterministic: edits are applied to a fresh checkout, tests must flip from fail to pass, the full existing suite must stay green, near-duplicates are rejected, and mutation testing checks the new tests actually bite. A bad proposal is dropped and logged in `run_report.json`.

**Variation strategy.** The five tasks touch different layers and behaviors: two new parameter types with different parsing rules (unit table vs ordered segments), a `Group` resolution and help-rendering change, a `termui.prompt` control-flow change, and a new output helper. The variation gate enforces that no two tasks share new symbols or reuse most of the instruction vocabulary.

**Assumptions.** Tasks are feature work only (no bug fixes). Each starts from the real 8.5.1 commit where all tests pass. Tests need no network or credentials. Features were checked as absent upstream by search at the base commit.

**Reused components.** Harbor 0.25 (task format and validation), pytest, git. Task instructions and tests follow SWE-bench-style fail_to_pass and pass_to_pass lists.

**AI tools declared.** Task proposals (instructions, solutions, tests) were written by an AI coding agent (Anthropic Claude-based assistant) working for the participant, then run through the gates above. The optional `llm` provider is untested. The demo video narration is synthetic speech (Sarvam AI Bulbul v3); slides were rendered from HTML with headless Chromium and the video assembled with ffmpeg.

**Known limits.** Replay-mode proposals are fixed; a live model would produce other tasks. Mutation operators are simple, line-level and Python-only, and 100% is a result of test strengthening after a first honest run exposed survivors (an earlier version of the stage had a bug that inflated scores; see README). Harbor validation evidence is listed in `validation/`. Earlier revisions excluded one upstream test file in Docker; the cause was a missing `less` binary in the image, now installed, so nothing is excluded.
