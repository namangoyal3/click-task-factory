# Add a duration parameter type

Add `click.DURATION`, an instance of a new `click.types.Duration` parameter type (exported from `click`), that converts compact duration strings into `datetime.timedelta` objects.

Rules:
- Accepted syntax is one or more `<number><unit>` segments, optionally separated by whitespace, with units `d`, `h`, `m`, `s` (days, hours, minutes, seconds), e.g. `"90s"`, `"1h30m"`, `"2d 4h"`, `"1.5h"`.
- Units are case-insensitive. Each unit may appear at most once, and segments must be in descending order of size (`d` before `h` before `m` before `s`). `"30m1h"` is invalid.
- Numbers may be fractional (`"0.5s"` -> 500 ms).
- A bare number with no unit (`"90"`) is interpreted as seconds. A `timedelta` input passes through unchanged. An `int` or `float` input is interpreted as seconds.
- Empty strings, negative numbers, unknown units and repeated units fail with `BadParameter`: `'<value>' is not a valid duration.`
- `Duration.name` is `"duration"` and its `repr` is `DURATION`.
