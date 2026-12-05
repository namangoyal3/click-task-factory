# Let `click.prompt` give up after a number of invalid answers

Add a keyword-only style parameter `max_attempts: int | None = None` to `click.prompt` (last parameter, after `show_choices`).

Behavior:
- `None` (the default) keeps today's behavior: prompt until a valid answer is entered or the user aborts.
- When an integer N >= 1 is given, count each answer that fails conversion (the `UsageError` branch that already prints `Error: ...`). After the Nth failed answer, print the usual `Error: ...` line for it and then raise `click.Abort` instead of prompting again.
- A valid answer on or before attempt N is returned normally. Empty input that falls back to a default is a valid attempt and is not counted as a failure; empty input with no default does not count as an attempt either.
- When the answer is accepted but a `confirmation_prompt` mismatch happens ("The two entered values do not match."), that does not count toward `max_attempts`.
- `max_attempts` values below 1 raise `ValueError("max_attempts must be at least 1")` immediately, before any prompt is shown.
