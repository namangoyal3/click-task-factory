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


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1GB", 1000**3),
        ("1TB", 1000**4),
        ("1TiB", 1024**4),
        ("3gib", 3 * 1024**3),
        ("1 mb", 1000**2),
    ],
)
def test_all_units(text, expected):
    assert click.BYTES.convert(text, None, None) == expected


def test_int_passthrough_and_bool_rejected():
    assert click.BYTES.convert(2048, None, None) == 2048
    assert click.BYTES.convert(0, None, None) == 0
    with pytest.raises(click.BadParameter):
        click.BYTES.convert(True, None, None)
