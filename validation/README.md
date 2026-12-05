# Validation evidence

Run 47562291343 is on the final task set (strengthened tests, corrected mutation stage). The earlier run 47560308379 passed on the first task set. Harbor 0.25.x, run on GitHub Actions (Docker) with `harbor run -p tasks/<task> -a nop|oracle`.

Run: https://github.com/namangoyal3/click-task-factory/actions/runs/47562291343

| task | nop | oracle |
|---|---|---|
| click-bytesize-param-type | 0.0 | 1.0 |
| click-duration-param-type | 0.0 | 1.0 |
| click-echo-table-helper | 0.0 | 1.0 |
| click-group-command-aliases | 0.0 | 1.0 |
| click-prompt-max-attempts | 0.0 | 1.0 |

Note: `tests/test_utils/test_echo_via_pager.py` from upstream click fails in the Docker image at the base commit
(it depends on terminal behavior), so every task's `test.sh` excludes that one file. Everything else in click's suite is
run as the pass-to-pass check.
