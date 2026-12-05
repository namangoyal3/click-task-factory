# Add a `click.echo_table` helper

Add `click.echo_table(rows, headers=None, *, file=None, err=False, color=None, align=None)` to `click.utils` and export it from `click`.

Behavior:
- `rows` is an iterable of row iterables. Cells are converted with `str()`; `None` becomes an empty string.
- Columns are separated by two spaces. Each column is as wide as its widest cell (including its header), measured with `click.utils` ANSI-aware width so styled text lines up. Trailing whitespace is stripped from every line.
- If `headers` is given, print it first, followed by a separator line made of `-` repeated to each column's width, joined by two spaces.
- `align` is an optional string with one character per column: `l` (left, default) or `r` (right). A shorter string pads with `l`. Any other character raises `ValueError`.
- Rows with fewer cells than the widest row are padded with empty cells. Rows with more cells than `headers` get blank header cells.
- Output goes through `click.echo`, so `file`, `err` and `color` are passed through. With no rows and no headers nothing is printed.
