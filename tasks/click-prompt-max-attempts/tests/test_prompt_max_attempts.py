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
    r, out = run("a\nb\nc\nd\n5\n")
    assert r.exit_code == 0 and out["value"] == 5


def test_abort_after_n_failures():
    r, out = run("a\nb\n5\n", max_attempts=2)
    assert r.exit_code == 1
    assert "value" not in out
    assert r.output.count("Error:") == 2
    assert "Aborted!" in r.output


def test_valid_on_last_attempt():
    r, out = run("a\n7\n", max_attempts=2)
    assert r.exit_code == 0 and out["value"] == 7


def test_single_attempt():
    r, out = run("x\n9\n", max_attempts=1)
    assert r.exit_code == 1 and r.output.count("Error:") == 1


def test_empty_default_not_counted():
    r, out = run("\n", max_attempts=1, default=3)
    assert r.exit_code == 0 and out["value"] == 3


def test_empty_without_default_not_counted():
    r, out = run("\n\nz\n4\n", max_attempts=2)
    assert r.exit_code == 0 and out["value"] == 4


def test_confirmation_mismatch_not_counted():
    out = {}

    @click.command()
    def cli():
        out["v"] = click.prompt("Pw", confirmation_prompt=True, max_attempts=1)

    r = CliRunner().invoke(cli, input="a\nb\nc\nc\n")
    assert r.exit_code == 0 and out["v"] == "c"
    assert "do not match" in r.output


@pytest.mark.parametrize("n", [0, -1])
def test_invalid_max_attempts(n):
    with pytest.raises(ValueError, match="max_attempts must be at least 1"):
        click.prompt("x", max_attempts=n)
