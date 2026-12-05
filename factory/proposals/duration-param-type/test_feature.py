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


def test_passthrough_and_numeric_inputs():
    td = timedelta(minutes=7)
    assert click.DURATION.convert(td, None, None) is td
    assert click.DURATION.convert(90, None, None) == timedelta(seconds=90)
    assert click.DURATION.convert(1.5, None, None) == timedelta(seconds=1.5)


def test_bool_rejected():
    with pytest.raises(click.BadParameter):
        click.DURATION.convert(True, None, None)
