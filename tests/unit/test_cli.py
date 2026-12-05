"""The Phase 0 CLI contract at the argument parser boundary."""

from importlib.metadata import version

import pytest
from typer.testing import CliRunner

from metadata_platform.cli import app

runner = CliRunner()


def test_version_uses_installed_distribution_metadata() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout == f"mdp {version('metadata-driven-data-platform')}\n"


def test_help_advertises_the_version_option() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "--version" in result.stdout


@pytest.mark.parametrize("arguments", [[], ["validate"], ["--unknown"]])
def test_usage_errors_fail_with_guidance(arguments: list[str]) -> None:
    result = runner.invoke(app, arguments)
    assert result.exit_code == 2
    assert "--help" in result.output
