from __future__ import annotations

from typer.testing import CliRunner

from albion_harness.cli import app

runner = CliRunner()
HELP_ENV = {"COLUMNS": "200", "NO_COLOR": "1", "TERM": "dumb"}


def test_help_lists_commands():
    result = runner.invoke(app, ["--help"], env=HELP_ENV)
    assert result.exit_code == 0
    assert "serve" in result.output
    assert "catalog" in result.output


def test_serve_help():
    result = runner.invoke(app, ["serve", "--help"], env=HELP_ENV)
    assert result.exit_code == 0
    assert "--host" in result.output
    assert "8765" in result.output
