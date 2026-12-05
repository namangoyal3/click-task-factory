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
    assert r.exit_code == 0 and r.output == "listing\n"
    r = CliRunner().invoke(make(), ["l"])
    assert r.output == "listing\n"
    r = CliRunner().invoke(make(), ["list"])
    assert r.output == "listing\n"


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

    assert CliRunner().invoke(cli, ["ls"]).output == "list\n"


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

    assert CliRunner().invoke(cli, ["r", "show"]).output == "shown\n"
