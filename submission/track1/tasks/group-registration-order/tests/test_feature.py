import click
from click.testing import CliRunner
import pytest

def test_help_completion_and_introspection():
    cli = click.Group("cli", sort_commands=False)
    cli.add_command(click.Command("stage"))
    cli.add_command(click.Command("apply"))
    cli.add_command(click.Command("internal", hidden=True))
    cli.add_command(click.Command("stage", help="Replacement"))
    ctx = click.Context(cli)
    assert cli.list_commands(ctx) == ["stage", "apply", "internal"]
    assert list(ctx.to_info_dict()["command"]["commands"]) == ["stage", "apply", "internal"]
    assert [item.value for item in cli.shell_complete(ctx, "")] == ["stage", "apply"]
    output = CliRunner().invoke(cli, ["--help"]).output
    assert output.index("stage") < output.index("apply")
    assert "internal" not in output
    assert "Replacement" in output


def test_collection_order_and_precedence():
    source = click.Group("source", commands=[click.Command("zebra"), click.Command("build")],
                         sort_commands=False)
    other = click.Group("other", commands=[click.Command("deploy"), click.Command("audit")])
    direct = click.Command("build", callback=lambda: click.echo("direct"))
    cli = click.CommandCollection("cli", sources=[source, other], commands=[direct],
                                  sort_commands=False)
    assert cli.list_commands(click.Context(cli)) == ["build", "zebra", "audit", "deploy"]
    assert CliRunner().invoke(cli, ["build"]).output == "direct\n"


def test_alphabetic_order_remains_default():
    for settings in ({}, {"sort_commands": True}):
        cli = click.Group("cli", commands=[click.Command("z"), click.Command("a")], **settings)
        assert cli.list_commands(click.Context(cli)) == ["a", "z"]
