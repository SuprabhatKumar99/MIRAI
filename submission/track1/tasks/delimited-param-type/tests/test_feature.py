import click
from click.testing import CliRunner
import pytest

def test_one_token_with_custom_separator():
    @click.command()
    @click.option("--ids", type=click.Delimited(int, separator="::"))
    @click.argument("label")
    def cli(ids, label):
        click.echo(f"{ids!r} {label}")

    result = CliRunner().invoke(cli, ["--ids", "1:: 2 ::3", "batch"])
    assert result.exit_code == 0, result.output
    assert result.output == "(1, 2, 3) batch\n"


def test_pre_split_input_and_inner_type():
    typ = click.Delimited(click.Choice(["North", "South"], case_sensitive=False))
    assert typ.convert([" north ", "SOUTH"], None, None) == ("North", "South")
    assert typ.convert(("South",), None, None) == ("South",)
    assert typ.convert(" North , south ", None, None) == ("North", "South")


def test_invalid_items():
    typ = click.Delimited(int)
    for value in ("1,,2", "1, ", "1,nope", 123):
        with pytest.raises(click.BadParameter):
            typ.convert(value, None, None)
    with pytest.raises(ValueError):
        click.Delimited(int, separator="")
