# Validation evidence

Run 47563701606 is on the final task set (strengthened tests, corrected mutation stage, pager tests no longer excluded). Earlier runs 47562291343 and 47560308379 passed on earlier task sets. Harbor 0.25.x, run on GitHub Actions (Docker) with `harbor run -p tasks/<task> -a nop|oracle`.

Run: https://github.com/namangoyal3/click-task-factory/actions/runs/47563701606

| task | nop | oracle |
|---|---|---|
| click-bytesize-param-type | 0.0 | 1.0 |
| click-duration-param-type | 0.0 | 1.0 |
| click-echo-table-helper | 0.0 | 1.0 |
| click-group-command-aliases | 0.0 | 1.0 |
| click-prompt-max-attempts | 0.0 | 1.0 |

Note: the first task set excluded `tests/test_utils/test_echo_via_pager.py` because it failed in the Docker image. Cause: the python:3.12-slim image has no `less`, which those tests call. The image now installs `less`, the exclusion is gone, and the whole upstream suite (2,434 tests) is the pass-to-pass check.
