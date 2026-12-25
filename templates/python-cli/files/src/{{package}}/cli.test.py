"""Tests for the commands."""

from importlib.metadata import version

from typer.testing import CliRunner

from {{package}} import cli

runner = CliRunner()


def test_version_is_shown() -> None:
    result = runner.invoke(cli.app, ["--version"])
    assert result.exit_code == 0
    assert result.output == version("{{package}}") + "\n"


def test_an_unknown_command_is_an_error() -> None:
    result = runner.invoke(cli.app, ["nope"])
    assert result.exit_code == 2
