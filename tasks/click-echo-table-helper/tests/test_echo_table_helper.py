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
    assert out == "a    1\nbbb  22\n"


def test_headers_and_separator():
    out = render([["x", 10]], headers=["name", "n"])
    assert out == "name  n\n----  --\nx     10\n"


def test_right_align():
    out = render([["a", 1], ["b", 100]], headers=["k", "v"], align="lr")
    assert out == "k    v\n-  ---\na    1\nb  100\n"


def test_short_align_pads_left():
    out = render([["a", "b"]], align="r")
    assert out == "a  b\n"


def test_none_and_ragged_rows():
    out = render([["a"], ["b", None, "c"]])
    assert out == "a\nb    c\n"


def test_extra_cells_get_blank_headers():
    out = render([["a", "b", "c"]], headers=["h"])
    assert out == "h\n-  -  -\na  b  c\n"


def test_ansi_width_is_ignored():
    red = click.style("ab", fg="red")
    out = render([[red, "1"], ["abcd", "2"]])
    plain = click.unstyle(out)
    assert plain == "ab    1\nabcd  2\n"


def test_empty_prints_nothing():
    assert render([]) == ""


def test_headers_only():
    assert render([], headers=["a", "bb"]) == "a  bb\n-  --\n"


def test_bad_align():
    with pytest.raises(ValueError):
        click.echo_table([["a"]], align="x")


def test_err_stream():
    @click.command()
    def cli():
        click.echo_table([["a", "b"]], err=True)

    r = CliRunner().invoke(cli)
    assert r.output == "a  b\n"


def test_default_goes_to_stdout_not_stderr():
    @click.command()
    def cli():
        click.echo_table([["a", "b"]])

    r = CliRunner().invoke(cli)
    assert r.stdout == "a  b\n"
    assert r.stderr == ""


def test_bad_align_message():
    with pytest.raises(ValueError, match="align may only contain 'l' and 'r'"):
        click.echo_table([["a"]], align="lx")
