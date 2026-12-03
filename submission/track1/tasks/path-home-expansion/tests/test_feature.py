import click
from click.testing import CliRunner
import pytest

def test_expand_before_validation_and_report_original_input(monkeypatch, tmp_path):
    from pathlib import Path

    config = tmp_path / "config.ini"
    config.touch()
    monkeypatch.setenv("HOME", str(tmp_path))

    @click.command()
    @click.argument("config", type=click.Path(exists=True, dir_okay=False, resolve_path=True,
                                              expand_user=True, path_type=Path))
    def cli(config):
        assert isinstance(config, Path)
        click.echo(config)

    result = CliRunner().invoke(cli, ["~/config.ini"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == str(config.resolve())
    missing = CliRunner().invoke(cli, ["~/missing"])
    assert missing.exit_code == 2
    assert "~/missing" in missing.output


def test_literal_mode_dash_and_bytes(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert click.Path(expand_user=False).convert("~/new", None, None) == "~/new"
    assert click.Path(expand_user=True, exists=True, allow_dash=True).convert("-", None, None) == "-"
    assert click.Path(expand_user=True, path_type=bytes).convert(b"~/new", None, None) == bytes(tmp_path / "new")


def test_expanded_executable_is_checked(monkeypatch, tmp_path):
    import os

    monkeypatch.setenv("HOME", str(tmp_path))
    target = tmp_path / "tool"
    target.touch()
    real_access = os.access
    monkeypatch.setattr(os, "access", lambda path, mode: path == str(target)
                        if mode == os.X_OK else real_access(path, mode))
    assert click.Path(expand_user=True, executable=True).convert("~/tool", None, None) == str(target)
