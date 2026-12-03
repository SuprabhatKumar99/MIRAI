import click
from click.testing import CliRunner
import pytest

def test_nested_command_reads_root_environment_source():
    @click.group()
    @click.option("--profile", envvar="TRACK1_PROFILE")
    def cli(profile):
        pass

    @cli.group()
    def server():
        pass

    @server.command()
    @click.pass_context
    def start(ctx):
        assert ctx.get_parameter_source("profile") is None
        assert "profile" not in ctx.params
        click.echo(ctx.get_parameter_source("profile", inherit=True).name)

    result = CliRunner().invoke(cli, ["server", "start"], env={"TRACK1_PROFILE": "dev"})
    assert result.exit_code == 0, result.exception
    assert result.output == "ENVIRONMENT\n"


def test_nearest_source_wins_including_defaults():
    cmd = click.Command("test")
    root = click.Context(cmd)
    middle = click.Context(cmd, parent=root)
    leaf = click.Context(cmd, parent=middle)
    root.set_parameter_source("profile", click.ParameterSource.COMMANDLINE)
    middle.set_parameter_source("profile", click.ParameterSource.DEFAULT)
    assert leaf.get_parameter_source("profile", inherit=True) is click.ParameterSource.DEFAULT
    leaf.set_parameter_source("profile", click.ParameterSource.PROMPT)
    assert leaf.get_parameter_source("profile", inherit=True) is click.ParameterSource.PROMPT


def test_absent_sources_and_explicit_opt_out():
    cmd = click.Command("test")
    root = click.Context(cmd)
    leaf = click.Context(cmd, parent=root)
    root.set_parameter_source("mode", click.ParameterSource.DEFAULT_MAP)
    assert leaf.get_parameter_source("mode", inherit=False) is None
    assert leaf.get_parameter_source("missing", inherit=True) is None
    assert root.get_parameter_source("missing", inherit=True) is None
