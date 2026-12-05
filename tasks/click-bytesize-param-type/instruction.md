# Add a human-readable byte size parameter type

Add `click.BYTES`, an instance of a new `click.types.ByteSize` parameter type (exported from `click`), that converts strings such as `"10MB"` into an integer number of bytes.

Rules:
- Format is a number followed by an optional unit, case-insensitive, optional whitespace between them: `"512"`, `"512B"`, `"1.5 KB"`, `"2gib"`.
- Decimal units (`KB`, `MB`, `GB`, `TB`) are powers of 1000. Binary units (`KiB`, `MiB`, `GiB`, `TiB`) are powers of 1024. No unit or `B` means bytes.
- Fractional numbers are allowed and the result is truncated to an `int` (`"1.5KB"` -> `1500`).
- An `int` input passes through unchanged. Negative numbers, unknown units and malformed text fail with the usual `BadParameter` error whose message starts with the offending value in quotes, e.g. `'10XB' is not a valid byte size.`
- `ByteSize.name` is `"bytes"` and its `repr` is `BYTES`.
