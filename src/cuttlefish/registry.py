from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

from cuttlefish.config import Settings
from cuttlefish.domain import FaultProfile, ModelScenario, TimingProfile
from cuttlefish.strategies import strategy_for


def _http_fault(
    status: int, error_type: str, code: str, message: str, **headers: str
) -> FaultProfile:
    return FaultProfile(
        type="http_error",
        status=status,
        error_type=error_type,
        code=code,
        message=message,
        headers=headers,
    )


BUILTIN_SCENARIOS: tuple[ModelScenario, ...] = (
    ModelScenario("cuttlefish/eliza", "eliza"),
    ModelScenario("cuttlefish/eliza-german", "eliza_german"),
    ModelScenario("cuttlefish/eliza-french", "eliza_french"),
    ModelScenario("cuttlefish/echo", "echo"),
    ModelScenario(
        "cuttlefish/fixed", "fixed", {"content": "This is a deterministic Cuttlefish response."}
    ),
    ModelScenario("cuttlefish/json", "json"),
    ModelScenario("cuttlefish/tool-call", "tool_call"),
    ModelScenario(
        "cuttlefish/eliza-slow",
        "eliza",
        timing=TimingProfile(first_token_delay_ms=500, inter_chunk_delay_ms=50),
    ),
    ModelScenario(
        "cuttlefish/eliza-slow-german",
        "eliza_german",
        timing=TimingProfile(first_token_delay_ms=500, inter_chunk_delay_ms=50),
    ),
    ModelScenario(
        "cuttlefish/eliza-slow-french",
        "eliza_french",
        timing=TimingProfile(first_token_delay_ms=500, inter_chunk_delay_ms=50),
    ),
    ModelScenario(
        "cuttlefish/error-400",
        "fixed",
        fault=_http_fault(
            400, "invalid_request_error", "synthetic_error", "Synthetic Cuttlefish invalid request."
        ),
    ),
    ModelScenario(
        "cuttlefish/error-401",
        "fixed",
        fault=_http_fault(
            401,
            "authentication_error",
            "invalid_api_key",
            "Synthetic Cuttlefish authentication failure.",
        ),
    ),
    ModelScenario(
        "cuttlefish/error-403",
        "fixed",
        fault=_http_fault(
            403, "permission_error", "permission_denied", "Synthetic Cuttlefish permission failure."
        ),
    ),
    ModelScenario(
        "cuttlefish/error-408",
        "fixed",
        fault=_http_fault(
            408, "request_timeout", "request_timeout", "Synthetic Cuttlefish timeout."
        ),
    ),
    ModelScenario(
        "cuttlefish/error-409",
        "fixed",
        fault=_http_fault(409, "conflict_error", "conflict", "Synthetic Cuttlefish conflict."),
    ),
    ModelScenario(
        "cuttlefish/error-429",
        "fixed",
        fault=_http_fault(
            429,
            "rate_limit_error",
            "rate_limit_exceeded",
            "Synthetic Cuttlefish rate limit.",
            **{"Retry-After": "1"},
        ),
    ),
    ModelScenario(
        "cuttlefish/error-500",
        "fixed",
        fault=_http_fault(
            500, "server_error", "synthetic_server_error", "Synthetic Cuttlefish server failure."
        ),
    ),
    ModelScenario(
        "cuttlefish/error-502",
        "fixed",
        fault=_http_fault(502, "server_error", "bad_gateway", "Synthetic Cuttlefish bad gateway."),
    ),
    ModelScenario(
        "cuttlefish/error-503",
        "fixed",
        fault=_http_fault(
            503,
            "server_error",
            "service_unavailable",
            "Synthetic Cuttlefish service unavailable.",
            **{"Retry-After": "1"},
        ),
    ),
    ModelScenario(
        "cuttlefish/error-504",
        "fixed",
        fault=_http_fault(
            504, "server_error", "gateway_timeout", "Synthetic Cuttlefish gateway timeout."
        ),
    ),
    ModelScenario(
        "cuttlefish/broken-stream",
        "fixed",
        {"content": "This stream ends early."},
        fault=FaultProfile(type="disconnect_after_chunks", after_chunks=1),
    ),
)


def _timing(raw: Any, settings: Settings) -> TimingProfile:
    source = raw if isinstance(raw, Mapping) else {}
    return TimingProfile(
        request_delay_ms=int(source.get("request_delay_ms", 0)),
        first_token_delay_ms=int(source.get("first_token_delay_ms", settings.first_token_delay_ms)),
        inter_chunk_delay_ms=int(source.get("inter_chunk_delay_ms", settings.inter_chunk_delay_ms)),
        final_chunk_delay_ms=int(source.get("final_chunk_delay_ms", 0)),
        jitter_ms=int(source.get("jitter_ms", 0)),
        maximum_duration_ms=int(source.get("maximum_duration_ms", 30_000)),
    )


def _fault(raw: Any) -> FaultProfile | None:
    if not isinstance(raw, Mapping):
        return None
    headers = raw.get("headers", {})
    if not isinstance(headers, Mapping):
        raise ValueError("fault headers must be a mapping")
    return FaultProfile(
        type=str(raw.get("type", "http_error")),
        status=int(raw["status"]) if "status" in raw else None,
        error_type=str(raw["error_type"]) if "error_type" in raw else None,
        code=str(raw["code"]) if "code" in raw else None,
        message=str(raw["message"]) if "message" in raw else None,
        headers={str(key): str(value) for key, value in headers.items()},
        after_chunks=int(raw["after_chunks"]) if "after_chunks" in raw else None,
    )


class ModelRegistry:
    def __init__(self, scenarios: Mapping[str, ModelScenario]) -> None:
        self._scenarios = dict(scenarios)

    @classmethod
    def from_settings(cls, settings: Settings) -> ModelRegistry:
        scenarios = {scenario.id: scenario for scenario in BUILTIN_SCENARIOS}
        for model_id, raw in settings.model_definitions.items():
            if not isinstance(raw, Mapping):
                raise ValueError(f"model {model_id!r} must be a mapping")
            strategy_name = str(raw.get("strategy", "fixed"))
            strategy_for(strategy_name)
            config = raw.get("config", {})
            if "response" in raw and isinstance(config, Mapping):
                config = {**config, "content": raw["response"]}
            if not isinstance(config, Mapping):
                raise ValueError(f"model {model_id!r} config must be a mapping")
            scenarios[str(model_id)] = ModelScenario(
                id=str(model_id),
                strategy_name=strategy_name,
                strategy_config=dict(config),
                timing=_timing(raw.get("timing"), settings),
                fault=_fault(raw.get("fault")),
            )
        if settings.default_model not in scenarios:
            raise ValueError(f"default model {settings.default_model!r} is not registered")
        return cls(scenarios)

    def get(self, model_id: str) -> ModelScenario | None:
        return self._scenarios.get(model_id)

    def __iter__(self) -> Iterator[ModelScenario]:
        return iter(sorted(self._scenarios.values(), key=lambda item: item.id))
