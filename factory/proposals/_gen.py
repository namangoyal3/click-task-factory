# One-off helper that wrote the recorded proposals (stands in for LLM output in replay mode).
import json, os, textwrap
def w(fid, title, instruction, edits, test):
    os.makedirs(fid, exist_ok=True)
    json.dump({"id": fid, "title": title, "instruction": instruction.strip()+"\n", "edits": edits}, open(f"{fid}/feature.json","w"), indent=1)
    open(f"{fid}/test_feature.py","w").write(textwrap.dedent(test).lstrip())

# ---- 1 bytes
w("bytesize-param-type", "ByteSize parameter type",
"""
# Add a human-readable byte size parameter type

Add `click.BYTES`, an instance of a new `click.types.ByteSize` parameter type (exported from `click`), that converts strings such as `"10MB"` into an integer number of bytes.

Rules:
- Format is a number followed by an optional unit, case-insensitive, optional whitespace between them: `"512"`, `"512B"`, `"1.5 KB"`, `"2gib"`.
- Decimal units (`KB`, `MB`, `GB`, `TB`) are powers of 1000. Binary units (`KiB`, `MiB`, `GiB`, `TiB`) are powers of 1024. No unit or `B` means bytes.
- Fractional numbers are allowed and the result is truncated to an `int` (`"1.5KB"` -> `1500`).
- An `int` input passes through unchanged. Negative numbers, unknown units and malformed text fail with the usual `BadParameter` error whose message starts with the offending value in quotes, e.g. `'10XB' is not a valid byte size.`
- `ByteSize.name` is `"bytes"` and its `repr` is `BYTES`.
""",
[{"file":"src/click/types.py","old":"BOOL: t.Final[BoolParamType] = BoolParamType()\n",
"new":'''BOOL: t.Final[BoolParamType] = BoolParamType()
BYTES: t.Final[ByteSize] = ByteSize()
'''},
{"file":"src/click/types.py","old":"class BoolParamType(ParamType[bool]):\n",
"new":'''class ByteSize(ParamType[int]):
    """Converts a human-readable size such as ``10MB`` or ``1.5GiB`` to an
    integer number of bytes."""

    name = "bytes"

    _units: dict[str, int] = {
        "": 1,
        "b": 1,
        "kb": 1000,
        "mb": 1000**2,
        "gb": 1000**3,
        "tb": 1000**4,
        "kib": 1024,
        "mib": 1024**2,
        "gib": 1024**3,
        "tib": 1024**4,
    }

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> int:
        if isinstance(value, int) and not isinstance(value, bool):
            return value

        match = re.fullmatch(r"\\s*(\\d+(?:\\.\\d+)?)\\s*([a-zA-Z]*)\\s*", str(value))
        factor = self._units.get(match.group(2).lower()) if match else None

        if match is None or factor is None:
            self.fail(_("{value!r} is not a valid byte size.").format(value=value), param, ctx)

        return int(float(match.group(1)) * factor)

    def __repr__(self) -> str:
        return "BYTES"


class BoolParamType(ParamType[bool]):
'''},
{"file":"src/click/types.py","old":"import os\nimport stat\n","new":"import os\nimport re\nimport stat\n"},
{"file":"src/click/__init__.py","old":"from .types import BOOL as BOOL\n","new":"from .types import BOOL as BOOL\nfrom .types import BYTES as BYTES\n"}],
'''
import click
import pytest
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0", 0),
        ("512", 512),
        ("512B", 512),
        ("1KB", 1000),
        ("1 kb", 1000),
        ("1.5KB", 1500),
        ("2MB", 2_000_000),
        ("1KiB", 1024),
        ("2gib", 2 * 1024**3),
        ("1.5 MiB", 1572864),
        ("  3TB ", 3 * 1000**4),
    ],
)
def test_bytes_conversion(text, expected):
    assert click.BYTES.convert(text, None, None) == expected


def test_int_passthrough():
    assert click.BYTES.convert(42, None, None) == 42


@pytest.mark.parametrize("bad", ["", "MB", "10XB", "-5MB", "1.2.3KB", "ten"])
def test_invalid(bad):
    with pytest.raises(click.BadParameter, match="is not a valid byte size"):
        click.BYTES.convert(bad, None, None)


def test_name_and_repr():
    assert click.types.ByteSize.name == "bytes"
    assert repr(click.BYTES) == "BYTES"
    assert isinstance(click.BYTES, click.types.ByteSize)


def test_option_integration():
    @click.command()
    @click.option("--limit", type=click.BYTES)
    def cli(limit):
        click.echo(repr(limit))

    r = CliRunner().invoke(cli, ["--limit", "2KiB"])
    assert r.exit_code == 0 and r.output.strip() == "2048"
    r = CliRunner().invoke(cli, ["--limit", "2QB"])
    assert r.exit_code == 2
    assert "'2QB' is not a valid byte size." in r.output
''')

# ---- 2 duration
w("duration-param-type", "Duration parameter type",
"""
# Add a duration parameter type

Add `click.DURATION`, an instance of a new `click.types.Duration` parameter type (exported from `click`), that converts compact duration strings into `datetime.timedelta` objects.

Rules:
- Accepted syntax is one or more `<number><unit>` segments, optionally separated by whitespace, with units `d`, `h`, `m`, `s` (days, hours, minutes, seconds), e.g. `"90s"`, `"1h30m"`, `"2d 4h"`, `"1.5h"`.
- Units are case-insensitive. Each unit may appear at most once, and segments must be in descending order of size (`d` before `h` before `m` before `s`). `"30m1h"` is invalid.
- Numbers may be fractional (`"0.5s"` -> 500 ms).
- A bare number with no unit (`"90"`) is interpreted as seconds. A `timedelta` input passes through unchanged. An `int` or `float` input is interpreted as seconds.
- Empty strings, negative numbers, unknown units and repeated units fail with `BadParameter`: `'<value>' is not a valid duration.`
- `Duration.name` is `"duration"` and its `repr` is `DURATION`.
""",
[{"file":"src/click/types.py","old":"BOOL: t.Final[BoolParamType] = BoolParamType()\n","new":"BOOL: t.Final[BoolParamType] = BoolParamType()\nDURATION: t.Final[Duration] = Duration()\n"},
{"file":"src/click/types.py","old":"class BoolParamType(ParamType[bool]):\n",
"new":'''class Duration(ParamType[timedelta]):
    """Converts compact duration strings such as ``1h30m`` to
    :class:`datetime.timedelta`."""

    name = "duration"

    _segments = re.compile(r"(\\d+(?:\\.\\d+)?)\\s*([dhms])", re.IGNORECASE)
    _order = "dhms"
    _seconds = {"d": 86400, "h": 3600, "m": 60, "s": 1}

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> timedelta:
        if isinstance(value, timedelta):
            return value

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return timedelta(seconds=value)

        text = str(value).strip()

        if re.fullmatch(r"\\d+(?:\\.\\d+)?", text):
            return timedelta(seconds=float(text))

        total = 0.0
        pos = 0
        last = -1
        valid = bool(text)

        while valid and pos < len(text):
            m = self._segments.match(text, pos)
            if m is None:
                valid = False
                break
            unit = m.group(2).lower()
            index = self._order.index(unit)
            if index <= last:
                valid = False
                break
            last = index
            total += float(m.group(1)) * self._seconds[unit]
            pos = m.end()
            while pos < len(text) and text[pos].isspace():
                pos += 1

        if not valid:
            self.fail(_("{value!r} is not a valid duration.").format(value=value), param, ctx)

        return timedelta(seconds=total)

    def __repr__(self) -> str:
        return "DURATION"


class BoolParamType(ParamType[bool]):
'''},
{"file":"src/click/types.py","old":"import os\nimport stat\n","new":"import os\nimport re\nimport stat\n"},
{"file":"src/click/types.py","old":"from datetime import datetime\n","new":"from datetime import datetime\nfrom datetime import timedelta\n"},
{"file":"src/click/__init__.py","old":"from .types import DateTime as DateTime\n","new":"from .types import DateTime as DateTime\nfrom .types import DURATION as DURATION\n"}],
'''
from datetime import timedelta

import click
import pytest
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("90s", timedelta(seconds=90)),
        ("90", timedelta(seconds=90)),
        ("1h30m", timedelta(hours=1, minutes=30)),
        ("2d 4h", timedelta(days=2, hours=4)),
        ("1D2H3M4S", timedelta(days=1, hours=2, minutes=3, seconds=4)),
        ("1.5h", timedelta(minutes=90)),
        ("0.5s", timedelta(milliseconds=500)),
        ("5m", timedelta(minutes=5)),
    ],
)
def test_duration_strings(text, expected):
    assert click.DURATION.convert(text, None, None) == expected


def test_passthrough_and_numbers():
    td = timedelta(minutes=3)
    assert click.DURATION.convert(td, None, None) is td
    assert click.DURATION.convert(30, None, None) == timedelta(seconds=30)
    assert click.DURATION.convert(1.5, None, None) == timedelta(seconds=1.5)


@pytest.mark.parametrize("bad", ["", "  ", "30m1h", "1h1h", "-5s", "5x", "h", "1h 30", "abc"])
def test_invalid(bad):
    with pytest.raises(click.BadParameter, match="is not a valid duration"):
        click.DURATION.convert(bad, None, None)


def test_name_and_repr():
    assert click.types.Duration.name == "duration"
    assert repr(click.DURATION) == "DURATION"


def test_option_integration():
    @click.command()
    @click.option("--every", type=click.DURATION)
    def cli(every):
        click.echo(every.total_seconds())

    r = CliRunner().invoke(cli, ["--every", "1m30s"])
    assert r.exit_code == 0 and r.output.strip() == "90.0"
    r = CliRunner().invoke(cli, ["--every", "30s1m"])
    assert r.exit_code == 2
    assert "'30s1m' is not a valid duration." in r.output
''')

# ---- 3 prompt max_attempts
w("prompt-max-attempts", "click.prompt max_attempts",
"""
# Let `click.prompt` give up after a number of invalid answers

Add a keyword-only style parameter `max_attempts: int | None = None` to `click.prompt` (last parameter, after `show_choices`).

Behavior:
- `None` (the default) keeps today's behavior: prompt until a valid answer is entered or the user aborts.
- When an integer N >= 1 is given, count each answer that fails conversion (the `UsageError` branch that already prints `Error: ...`). After the Nth failed answer, print the usual `Error: ...` line for it and then raise `click.Abort` instead of prompting again.
- A valid answer on or before attempt N is returned normally. Empty input that falls back to a default is a valid attempt and is not counted as a failure; empty input with no default does not count as an attempt either.
- When the answer is accepted but a `confirmation_prompt` mismatch happens ("The two entered values do not match."), that does not count toward `max_attempts`.
- `max_attempts` values below 1 raise `ValueError("max_attempts must be at least 1")` immediately, before any prompt is shown.
""",
[{"file":"src/click/termui.py","old":'''    err: bool = False,
    show_choices: bool = True,
) -> str: ...
''',"new":'''    err: bool = False,
    show_choices: bool = True,
    max_attempts: int | None = None,
) -> str: ...
'''},
{"file":"src/click/termui.py","old":'''    err: bool = False,
    show_choices: bool = True,
) -> V: ...
''',"new":'''    err: bool = False,
    show_choices: bool = True,
    max_attempts: int | None = None,
) -> V: ...
'''},
{"file":"src/click/termui.py","old":'''    err: bool = False,
    show_choices: bool = True,
) -> V:
    """Prompts a user for input.''',"new":'''    err: bool = False,
    show_choices: bool = True,
    max_attempts: int | None = None,
) -> V:
    """Prompts a user for input.'''},
{"file":"src/click/termui.py","old":'''    .. versionchanged:: 8.5.0
        Generically typed''',"new":'''    :param max_attempts: give up and raise :exc:`Abort` after this many
                         answers that fail conversion. ``None`` prompts
                         until a valid answer is given.

    .. versionchanged:: 8.5.0
        Generically typed'''},
{"file":"src/click/termui.py","old":'''    def prompt_func(text: str) -> str:
        f = hidden_prompt_func if hide_input else visible_prompt_func''',"new":'''    if max_attempts is not None and max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    failures = 0

    def prompt_func(text: str) -> str:
        f = hidden_prompt_func if hide_input else visible_prompt_func'''},
{"file":"src/click/termui.py","old":'''            echo(_("Error: {message}").format(message=message), err=err)
            continue
        if not confirmation_prompt:''',"new":'''            echo(_("Error: {message}").format(message=message), err=err)
            failures += 1
            if max_attempts is not None and failures >= max_attempts:
                raise Abort() from None
            continue
        if not confirmation_prompt:'''}],
'''
import click
import pytest
from click.testing import CliRunner


def run(inputs, **kw):
    out = {}

    @click.command()
    def cli():
        out["value"] = click.prompt("Num", type=int, **kw)

    r = CliRunner().invoke(cli, input=inputs)
    return r, out


def test_default_unlimited():
    r, out = run("a\\nb\\nc\\nd\\n5\\n")
    assert r.exit_code == 0 and out["value"] == 5


def test_abort_after_n_failures():
    r, out = run("a\\nb\\n5\\n", max_attempts=2)
    assert r.exit_code == 1
    assert "value" not in out
    assert r.output.count("Error:") == 2
    assert "Aborted!" in r.output


def test_valid_on_last_attempt():
    r, out = run("a\\n7\\n", max_attempts=2)
    assert r.exit_code == 0 and out["value"] == 7


def test_single_attempt():
    r, out = run("x\\n9\\n", max_attempts=1)
    assert r.exit_code == 1 and r.output.count("Error:") == 1


def test_empty_default_not_counted():
    r, out = run("\\n", max_attempts=1, default=3)
    assert r.exit_code == 0 and out["value"] == 3


def test_empty_without_default_not_counted():
    r, out = run("\\n\\nz\\n4\\n", max_attempts=2)
    assert r.exit_code == 0 and out["value"] == 4


def test_confirmation_mismatch_not_counted():
    out = {}

    @click.command()
    def cli():
        out["v"] = click.prompt("Pw", confirmation_prompt=True, max_attempts=1)

    r = CliRunner().invoke(cli, input="a\\nb\\nc\\nc\\n")
    assert r.exit_code == 0 and out["v"] == "c"
    assert "do not match" in r.output


@pytest.mark.parametrize("n", [0, -1])
def test_invalid_max_attempts(n):
    with pytest.raises(ValueError, match="max_attempts must be at least 1"):
        click.prompt("x", max_attempts=n)
''')

# ---- 4 aliases
w("group-command-aliases", "Command aliases for groups",
"""
# Add command aliases to `click.Group`

Allow commands in a group to be invoked by alternative names.

API:
- `Group.command(..., aliases=[...])` and `Group.group(..., aliases=[...])` accept an `aliases` keyword (a list of strings). It is consumed by the group and is not passed to the command class.
- `Group.add_alias(alias, name)` registers `alias` for the already-registered command `name`. It raises `KeyError` if `name` is not registered and `ValueError` if `alias` is already a command name or an alias.
- `Group.aliases` is a `dict[str, str]` mapping alias -> canonical command name (empty by default).

Behavior:
- `Group.get_command(ctx, alias)` returns the aliased command. Invoking `cli ls` runs the command registered as `list`.
- `Group.list_commands` returns canonical names only, so aliases do not appear in the `Commands:` section of `--help`.
- In the help output, a command that has aliases shows them after its name in the `Commands:` listing, formatted `list (ls)`; with several aliases `list (ls, l)`, in registration order. Commands with no aliases are unchanged.
- The context's `info_name` for an aliased invocation is the canonical command name (`list`), not the alias.
""",
[{"file":"src/click/core.py","old":'''        return self.commands.get(cmd_name)

    def list_commands(self, ctx: Context) -> list[str]:
        """Returns a list of subcommand names in the order they should appear."""
        return sorted(self.commands)
''',"new":'''        return self.commands.get(self.aliases.get(cmd_name, cmd_name))

    def add_alias(self, alias: str, name: str) -> None:
        """Register ``alias`` as another name for the command ``name``."""
        if name not in self.commands:
            raise KeyError(name)

        if alias in self.commands or alias in self.aliases:
            raise ValueError(f"{alias!r} is already registered in this group.")

        self.aliases[alias] = name

    def list_commands(self, ctx: Context) -> list[str]:
        """Returns a list of subcommand names in the order they should appear."""
        return sorted(self.commands)
'''},
{"file":"src/click/core.py","old":'''        def decorator(f: t.Callable[..., t.Any]) -> Command:
            cmd: Command = command(*args, **kwargs)(f)
            self.add_command(cmd)
            return cmd
''',"new":'''        aliases = kwargs.pop("aliases", None) or []

        def decorator(f: t.Callable[..., t.Any]) -> Command:
            cmd: Command = command(*args, **kwargs)(f)
            self.add_command(cmd)
            for alias in aliases:
                self.add_alias(alias, cmd.name)  # type: ignore[arg-type]
            return cmd
'''}],
'''
import click
from click.testing import CliRunner


def make():
    @click.group()
    def cli():
        pass

    @cli.command(name="list", aliases=["ls", "l"])
    def list_():
        """List things."""
        click.echo("listing")

    @cli.command()
    def status():
        """Show status."""
        click.echo("status")

    return cli


def test_alias_invokes_command():
    r = CliRunner().invoke(make(), ["ls"])
    assert r.exit_code == 0 and r.output == "listing\\n"
    r = CliRunner().invoke(make(), ["l"])
    assert r.output == "listing\\n"
    r = CliRunner().invoke(make(), ["list"])
    assert r.output == "listing\\n"


def test_aliases_mapping_and_list_commands():
    cli = make()
    assert cli.aliases == {"ls": "list", "l": "list"}
    ctx = click.Context(cli)
    assert cli.list_commands(ctx) == ["list", "status"]
    assert cli.get_command(ctx, "ls") is cli.commands["list"]
    assert cli.get_command(ctx, "nope") is None


def test_help_shows_aliases():
    r = CliRunner().invoke(make(), ["--help"])
    assert "list (ls, l)" in r.output
    assert "List things." in r.output
    lines = [x for x in r.output.splitlines() if x.strip().startswith("status")]
    assert lines and "(" not in lines[0]


def test_info_name_is_canonical():
    @click.group()
    def cli():
        pass

    @cli.command(name="list", aliases=["ls"])
    @click.pass_context
    def list_(ctx):
        click.echo(ctx.info_name)

    assert CliRunner().invoke(cli, ["ls"]).output == "list\\n"


def test_add_alias_errors():
    cli = make()
    try:
        cli.add_alias("x", "missing")
    except KeyError:
        pass
    else:
        raise AssertionError("expected KeyError")
    for dup in ("status", "ls"):
        try:
            cli.add_alias(dup, "list")
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")


def test_group_aliases_for_subgroups():
    @click.group()
    def cli():
        pass

    @cli.group(name="remote", aliases=["r"])
    def remote():
        pass

    @remote.command()
    def show():
        click.echo("shown")

    assert CliRunner().invoke(cli, ["r", "show"]).output == "shown\\n"
''')

# ---- 5 echo_table
w("echo-table-helper", "click.echo_table",
"""
# Add a `click.echo_table` helper

Add `click.echo_table(rows, headers=None, *, file=None, err=False, color=None, align=None)` to `click.utils` and export it from `click`.

Behavior:
- `rows` is an iterable of row iterables. Cells are converted with `str()`; `None` becomes an empty string.
- Columns are separated by two spaces. Each column is as wide as its widest cell (including its header), measured with `click.utils` ANSI-aware width so styled text lines up. Trailing whitespace is stripped from every line.
- If `headers` is given, print it first, followed by a separator line made of `-` repeated to each column's width, joined by two spaces.
- `align` is an optional string with one character per column: `l` (left, default) or `r` (right). A shorter string pads with `l`. Any other character raises `ValueError`.
- Rows with fewer cells than the widest row are padded with empty cells. Rows with more cells than `headers` get blank header cells.
- Output goes through `click.echo`, so `file`, `err` and `color` are passed through. With no rows and no headers nothing is printed.
""",
[{"file":"src/click/utils.py","old":"def echo(\n","new":'''def echo_table(
    rows: cabc.Iterable[cabc.Iterable[t.Any]],
    headers: cabc.Sequence[t.Any] | None = None,
    *,
    file: t.IO[t.Any] | None = None,
    err: bool = False,
    color: bool | None = None,
    align: str | None = None,
) -> None:
    """Print rows as a column-aligned text table."""
    align = align or ""

    if any(c not in "lr" for c in align):
        raise ValueError("align may only contain 'l' and 'r'")

    def to_cell(x: t.Any) -> str:
        return "" if x is None else str(x)

    body = [[to_cell(c) for c in row] for row in rows]
    head = [to_cell(c) for c in headers] if headers is not None else None
    ncols = max([len(r) for r in body] + [len(head) if head else 0], default=0)

    if ncols == 0:
        return

    def pad_row(row: list[str]) -> list[str]:
        return row + [""] * (ncols - len(row))

    body = [pad_row(r) for r in body]

    if head is not None:
        head = pad_row(head)

    widths = [
        max(term_len(r[i]) for r in ([head] if head else []) + body)
        for i in range(ncols)
    ]

    def fmt(row: list[str]) -> str:
        parts = []
        for i, cell in enumerate(row):
            gap = " " * (widths[i] - term_len(cell))
            right = i < len(align) and align[i] == "r"
            parts.append(gap + cell if right else cell + gap)
        return "  ".join(parts).rstrip()

    if head is not None:
        echo(fmt(head), file=file, err=err, color=color)
        echo("  ".join("-" * w for w in widths), file=file, err=err, color=color)

    for row in body:
        echo(fmt(row), file=file, err=err, color=color)


def echo(
'''},
{"file":"src/click/utils.py","old":"from ._compat import strip_ansi\n","new":"from ._compat import strip_ansi\nfrom ._compat import term_len\n"},
{"file":"src/click/__init__.py","old":"from .utils import echo as echo\n","new":"from .utils import echo as echo\nfrom .utils import echo_table as echo_table\n"}],
'''
import click
import pytest
from click.testing import CliRunner


def render(*args, **kw):
    @click.command()
    def cli():
        click.echo_table(*args, **kw)

    r = CliRunner().invoke(cli)
    assert r.exit_code == 0, r.output
    return r.output


def test_basic_alignment():
    out = render([["a", 1], ["bbb", 22]])
    assert out == "a    1\\nbbb  22\\n"


def test_headers_and_separator():
    out = render([["x", 10]], headers=["name", "n"])
    assert out == "name  n\\n----  --\\nx     10\\n"


def test_right_align():
    out = render([["a", 1], ["b", 100]], headers=["k", "v"], align="lr")
    assert out == "k    v\\n-  ---\\na    1\\nb  100\\n"


def test_short_align_pads_left():
    out = render([["a", "b"]], align="r")
    assert out == "a  b\\n"


def test_none_and_ragged_rows():
    out = render([["a"], ["b", None, "c"]])
    assert out == "a\\nb    c\\n"


def test_extra_cells_get_blank_headers():
    out = render([["a", "b", "c"]], headers=["h"])
    assert out == "h\\n-  -  -\\na  b  c\\n"


def test_ansi_width_is_ignored():
    red = click.style("ab", fg="red")
    out = render([[red, "1"], ["abcd", "2"]])
    plain = click.unstyle(out)
    assert plain == "ab    1\\nabcd  2\\n"


def test_empty_prints_nothing():
    assert render([]) == ""


def test_headers_only():
    assert render([], headers=["a", "bb"]) == "a  bb\\n-  --\\n"


def test_bad_align():
    with pytest.raises(ValueError):
        click.echo_table([["a"]], align="x")


def test_err_stream():
    @click.command()
    def cli():
        click.echo_table([["a", "b"]], err=True)

    r = CliRunner().invoke(cli)
    assert r.output == "a  b\\n"
''')
print("ok")

# ---- alias feature: extra edits (constructor, group() decorator, name resolution, help)
p = "group-command-aliases/feature.json"
d = json.load(open(p))
d["edits"] += [
{"file":"src/click/core.py","old":"        self.commands = commands\n","new":"        self.commands = commands\n        #: Maps alias -> canonical command name.\n        self.aliases: dict[str, str] = {}\n"},
{"file":"src/click/core.py","old":"""        def decorator(f: t.Callable[..., t.Any]) -> Group:
            cmd: Group = group(*args, **kwargs)(f)
            self.add_command(cmd)
            return cmd
""","new":"""        aliases = kwargs.pop("aliases", None) or []

        def decorator(f: t.Callable[..., t.Any]) -> Group:
            cmd: Group = group(*args, **kwargs)(f)
            self.add_command(cmd)
            for alias in aliases:
                self.add_alias(alias, cmd.name)  # type: ignore[arg-type]
            return cmd
"""},
{"file":"src/click/core.py","old":"        return cmd_name if cmd else None, cmd, args[1:]\n\n    def shell_complete(self, ctx: Context, incomplete: str) -> list[CompletionItem]:\n        \"\"\"Return a list of completions for the incomplete value. Looks\n        at the names of options, subcommands, and chained\n        multi-commands.",
"new":"        canonical = self.aliases.get(cmd_name, cmd_name)\n        return canonical if cmd else None, cmd, args[1:]\n\n    def shell_complete(self, ctx: Context, incomplete: str) -> list[CompletionItem]:\n        \"\"\"Return a list of completions for the incomplete value. Looks\n        at the names of options, subcommands, and chained\n        multi-commands."},
{"file":"src/click/core.py","old":"            limit = formatter.width - 6 - max(len(cmd[0]) for cmd in commands)\n\n            rows = []\n            for subcommand, cmd in commands:\n                help = cmd.get_short_help_str(limit)\n                rows.append((subcommand, help))\n",
"new":"            labels = {}\n            for subcommand, _cmd in commands:\n                names = [a for a, target in self.aliases.items() if target == subcommand]\n                labels[subcommand] = (\n                    f\"{subcommand} ({', '.join(names)})\" if names else subcommand\n                )\n\n            limit = formatter.width - 6 - max(len(v) for v in labels.values())\n\n            rows = []\n            for subcommand, cmd in commands:\n                help = cmd.get_short_help_str(limit)\n                rows.append((labels[subcommand], help))\n"}]
json.dump(d, open(p, "w"), indent=1)
