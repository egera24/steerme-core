from __future__ import annotations

from typer.testing import CliRunner

from steerme import __version__
from steerme.cli import app

runner = CliRunner()


def test_version_constant() -> None:
    assert __version__ == "0.1.0.dev0"


def test_version_command() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.output.strip() == __version__


def test_version_flag() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == __version__
