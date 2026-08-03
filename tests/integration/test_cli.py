from __future__ import annotations

from typer.testing import CliRunner

from mocktopus.cli import app

runner = CliRunner(env={"TERM": "dumb"})


def test_version_and_models_commands() -> None:
    version = runner.invoke(app, ["version"])
    assert version.exit_code == 0
    assert version.stdout.strip() == "1.0.0"
    models = runner.invoke(app, ["models"])
    assert models.exit_code == 0
    assert "mocktopus/eliza" in models.stdout
    serve_help = runner.invoke(app, ["serve", "--help"])
    assert serve_help.exit_code == 0
    assert "--bearer-token" in serve_help.stdout


def test_validate_config_command(tmp_path) -> None:
    valid = tmp_path / "valid.yaml"
    valid.write_text("models: {}\n", encoding="utf-8")
    result = runner.invoke(app, ["validate-config", str(valid)])
    assert result.exit_code == 0
    invalid = tmp_path / "invalid.yaml"
    invalid.write_text("models:\n  bad:\n    strategy: unknown\n", encoding="utf-8")
    result = runner.invoke(app, ["validate-config", str(invalid)])
    assert result.exit_code == 1
    assert "unknown strategy" in result.stderr
