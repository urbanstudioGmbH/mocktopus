from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Annotated

import typer

from mocktopus import __version__
from mocktopus.config import load_settings
from mocktopus.registry import ModelRegistry

app = typer.Typer(
    name="mocktopus",
    help="Eight tentacles. Zero parameters.",
    no_args_is_help=True,
    add_completion=False,
)


@app.command()
def serve(
    host: Annotated[str | None, typer.Option(help="Address to bind.")] = None,
    port: Annotated[int | None, typer.Option(help="TCP port to bind.")] = None,
    config: Annotated[Path | None, typer.Option(exists=True, dir_okay=False)] = None,
    default_model: Annotated[str | None, typer.Option()] = None,
    seed: Annotated[int | None, typer.Option()] = None,
    strictness: Annotated[str | None, typer.Option()] = None,
    log_level: Annotated[str | None, typer.Option()] = None,
    bearer_token: Annotated[
        str | None,
        typer.Option(help="Require this bearer token for all /v1 API requests."),
    ] = None,
    require_api_key: Annotated[
        bool | None, typer.Option("--require-api-key/--no-require-api-key")
    ] = None,
    reload: Annotated[
        bool, typer.Option(help="Reload on source changes (development only).")
    ] = False,
) -> None:
    """Start the Mocktopus HTTP server."""
    import uvicorn

    from mocktopus.app import create_app

    overrides = {
        "host": host,
        "port": port,
        "default_model": default_model,
        "default_seed": seed,
        "strictness": strictness,
        "log_level": log_level,
        "bearer_token": bearer_token,
        "require_api_key": require_api_key,
    }
    try:
        settings = load_settings(config_path=config, cli_overrides=overrides)
        ModelRegistry.from_settings(settings)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    if reload:
        mapping = {
            "MOCKTOPUS_HOST": settings.host,
            "MOCKTOPUS_PORT": settings.port,
            "MOCKTOPUS_DEFAULT_MODEL": settings.default_model,
            "MOCKTOPUS_DEFAULT_SEED": settings.default_seed,
            "MOCKTOPUS_STRICTNESS": settings.strictness,
            "MOCKTOPUS_LOG_LEVEL": settings.log_level,
            "MOCKTOPUS_REQUIRE_API_KEY": str(settings.require_api_key).lower(),
        }
        for key, value in mapping.items():
            os.environ[key] = str(value)
        if config:
            os.environ["MOCKTOPUS_CONFIG"] = str(config)
        if settings.bearer_token is not None:
            os.environ["MOCKTOPUS_BEARER_TOKEN"] = settings.bearer_token
        uvicorn.run(
            "mocktopus.app:app",
            host=settings.host,
            port=settings.port,
            log_level=settings.log_level,
            reload=True,
        )
        return
    uvicorn.run(
        create_app(settings), host=settings.host, port=settings.port, log_level=settings.log_level
    )


@app.command("models")
def models_command(
    config: Annotated[Path | None, typer.Option(exists=True, dir_okay=False)] = None,
) -> None:
    """List enabled synthetic models."""
    try:
        registry = ModelRegistry.from_settings(load_settings(config_path=config))
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(json.dumps([scenario.id for scenario in registry], indent=2))


@app.command("validate-config")
def validate_config(path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    """Validate a YAML configuration file."""
    try:
        ModelRegistry.from_settings(load_settings(config_path=path, environ={}))
    except ValueError as exc:
        typer.echo(f"Invalid configuration: {exc}", err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"Configuration is valid: {path}")


@app.command()
def version() -> None:
    """Print the installed Mocktopus version."""
    typer.echo(__version__)
