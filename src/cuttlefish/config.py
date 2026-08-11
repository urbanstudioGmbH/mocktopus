from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml


def _env_bool(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"expected a boolean, got {value!r}")


@dataclass(frozen=True, slots=True)
class Settings:
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "info"
    default_model: str = "cuttlefish/eliza"
    default_seed: int = 0
    strictness: str = "lenient"
    config_path: Path | None = None
    bearer_token: str | None = None
    require_api_key: bool = False
    api_keys: tuple[str, ...] = ()
    first_token_delay_ms: int = 0
    inter_chunk_delay_ms: int = 0
    max_output_characters: int = 65_536
    max_request_bytes: int = 1_048_576
    max_messages: int = 256
    max_text_characters: int = 262_144
    max_tools: int = 64
    max_tool_schema_depth: int = 12
    enable_docs: bool = True
    scenario_header: bool = False
    chunker: str = "word"
    chunk_size: int = 8
    deterministic: bool = False
    model_definitions: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 1 <= self.port <= 65_535:
            raise ValueError("port must be between 1 and 65535")
        if self.strictness not in {"lenient", "strict", "diagnostic"}:
            raise ValueError("strictness must be lenient, strict, or diagnostic")
        if self.chunker not in {"whole", "word", "character", "fixed", "pattern"}:
            raise ValueError("chunker must be whole, word, character, fixed, or pattern")
        for name in (
            "first_token_delay_ms",
            "inter_chunk_delay_ms",
            "max_output_characters",
            "max_request_bytes",
            "max_messages",
            "max_text_characters",
            "max_tools",
            "max_tool_schema_depth",
            "chunk_size",
        ):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must not be negative")
        if self.bearer_token is not None and not self.bearer_token:
            raise ValueError("bearer_token must not be empty")
        if self.require_api_key and not self.api_keys and self.bearer_token is None:
            raise ValueError("require_api_key is enabled but no API keys are configured")

    @property
    def authentication_enabled(self) -> bool:
        return self.bearer_token is not None or self.require_api_key

    @property
    def accepted_bearer_tokens(self) -> tuple[str, ...]:
        if self.bearer_token is not None:
            return (self.bearer_token, *self.api_keys)
        return self.api_keys


ENV_MAP: dict[str, tuple[str, Any]] = {
    "CUTTLEFISH_HOST": ("host", str),
    "CUTTLEFISH_PORT": ("port", int),
    "CUTTLEFISH_LOG_LEVEL": ("log_level", str),
    "CUTTLEFISH_DEFAULT_MODEL": ("default_model", str),
    "CUTTLEFISH_DEFAULT_SEED": ("default_seed", int),
    "CUTTLEFISH_SEED": ("default_seed", int),
    "CUTTLEFISH_STRICTNESS": ("strictness", str),
    "CUTTLEFISH_BEARER_TOKEN": ("bearer_token", str),
    "CUTTLEFISH_REQUIRE_API_KEY": ("require_api_key", _env_bool),
    "CUTTLEFISH_FIRST_TOKEN_DELAY_MS": ("first_token_delay_ms", int),
    "CUTTLEFISH_INTER_CHUNK_DELAY_MS": ("inter_chunk_delay_ms", int),
    "CUTTLEFISH_MAX_OUTPUT_CHARACTERS": ("max_output_characters", int),
    "CUTTLEFISH_MAX_REQUEST_BYTES": ("max_request_bytes", int),
    "CUTTLEFISH_ENABLE_DOCS": ("enable_docs", _env_bool),
    "CUTTLEFISH_SCENARIO_HEADER": ("scenario_header", _env_bool),
    "CUTTLEFISH_CHUNKER": ("chunker", str),
    "CUTTLEFISH_DETERMINISTIC": ("deterministic", _env_bool),
}


def _from_yaml(path: Path) -> dict[str, Any]:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"cannot load configuration {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError("configuration root must be a mapping")
    server = raw.get("server", {}) or {}
    streaming = raw.get("streaming", {}) or {}
    logging = raw.get("logging", {}) or {}
    if not all(isinstance(section, dict) for section in (server, streaming, logging)):
        raise ValueError("server, streaming, and logging sections must be mappings")
    result: dict[str, Any] = {}
    result.update(server)
    if "level" in logging:
        result["log_level"] = logging["level"]
    for source, target in (
        ("first_token_delay_ms", "first_token_delay_ms"),
        ("inter_chunk_delay_ms", "inter_chunk_delay_ms"),
        ("chunker", "chunker"),
    ):
        if source in streaming:
            result[target] = streaming[source]
    models = raw.get("models", {}) or {}
    if not isinstance(models, dict):
        raise ValueError("models must be a mapping")
    result["model_definitions"] = models
    allowed = set(Settings.__dataclass_fields__) - {"config_path"}
    unknown = sorted(set(result) - allowed)
    if unknown:
        raise ValueError(f"unknown configuration key(s): {', '.join(unknown)}")
    return result


def load_settings(
    *,
    config_path: str | Path | None = None,
    cli_overrides: Mapping[str, Any] | None = None,
    environ: Mapping[str, str] | None = None,
) -> Settings:
    env = os.environ if environ is None else environ
    selected_path = config_path or env.get("CUTTLEFISH_CONFIG")
    values: dict[str, Any] = {}
    path: Path | None = None
    if selected_path:
        path = Path(selected_path)
        values.update(_from_yaml(path))
    for key, (field_name, converter) in ENV_MAP.items():
        if key in env:
            try:
                values[field_name] = converter(env[key])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid {key}: {exc}") from exc
    if "CUTTLEFISH_API_KEYS" in env:
        values["api_keys"] = tuple(
            v.strip() for v in env["CUTTLEFISH_API_KEYS"].split(",") if v.strip()
        )
    for key, value in (cli_overrides or {}).items():
        if value is not None:
            values[key] = value
    values["config_path"] = path
    return Settings(**values)


def with_overrides(settings: Settings, **values: Any) -> Settings:
    return replace(settings, **{key: value for key, value in values.items() if value is not None})
