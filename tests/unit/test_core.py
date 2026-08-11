from __future__ import annotations

import pytest

from cuttlefish.config import Settings, load_settings
from cuttlefish.domain import CompletionContext, CompletionResult, NormalizedMessage
from cuttlefish.engine import CompletionEngine, apply_post_processing
from cuttlefish.ids import DefaultRuntimeProvider, stable_digest, stable_seed
from cuttlefish.protocol import ChatCompletionRequest
from cuttlefish.registry import ModelRegistry
from cuttlefish.strategies import (
    ElizaStrategy,
    FrenchElizaStrategy,
    GermanElizaStrategy,
    ScriptedStrategy,
    reflect,
)
from cuttlefish.streaming import chunk_text
from cuttlefish.usage import estimate_text


def test_stable_digest_and_seed_ignore_python_hash_randomization() -> None:
    value = {"z": "🐙", "a": [1, 2]}
    assert stable_digest(value) == stable_digest({"a": [1, 2], "z": "🐙"})
    assert stable_seed(value, 4) == stable_seed(value, 4)


def test_deterministic_runtime_provider() -> None:
    provider = DefaultRuntimeProvider(deterministic=True)
    digest = stable_digest({"request": 1})
    assert provider.completion_id(digest) == provider.completion_id(digest)
    assert provider.tool_call_id(digest, 0) != provider.tool_call_id(digest, 1)
    assert provider.created(digest) == provider.created(digest)


def test_reflection_preserves_punctuation_and_changes_person() -> None:
    assert reflect("I am worried about my tests") == "you are worried about your tests"


@pytest.mark.parametrize(
    ("strategy", "kwargs"),
    [
        ("whole", {}),
        ("word", {}),
        ("character", {}),
        ("fixed", {"size": 3}),
        ("pattern", {"pattern": (1, 2, 4)}),
    ],
)
def test_chunkers_reconstruct_unicode(strategy: str, kwargs: dict[str, object]) -> None:
    text = "Eight 🐙 arms.\nExactly."
    assert "".join(chunk_text(text, strategy, **kwargs)) == text


def test_stop_and_length_post_processing() -> None:
    stopped = apply_post_processing(
        CompletionResult(content="alpha STOP omega"),
        stop_sequences=("STOP",),
        max_tokens=None,
        max_characters=100,
    )
    assert stopped.content == "alpha "
    assert stopped.finish_reason == "stop"
    shortened = apply_post_processing(
        CompletionResult(content="abcdefghijk"),
        stop_sequences=(),
        max_tokens=2,
        max_characters=100,
    )
    assert shortened.content == "abcdefgh"
    assert shortened.finish_reason == "length"


def test_token_estimate_is_bounded_and_deterministic() -> None:
    assert estimate_text("") == 1
    assert estimate_text("12345") == 2


@pytest.mark.asyncio
async def test_eliza_is_deterministic_and_uses_latest_user_message() -> None:
    context = CompletionContext(
        request_id="req",
        model="cuttlefish/eliza",
        messages=(
            NormalizedMessage("user", "Hello"),
            NormalizedMessage("assistant", "Hello"),
            NormalizedMessage("user", "I feel nervous"),
        ),
        tools=(),
        tool_choice=None,
        response_format=None,
        seed=7,
        max_output_tokens=None,
        stop_sequences=(),
        metadata={},
    )
    strategy = ElizaStrategy()
    first = await strategy.complete(context, {})
    second = await strategy.complete(context, {})
    assert first == second
    assert "nervous" in (first.content or "")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("strategy", "model", "message", "expected"),
    [
        (
            GermanElizaStrategy(),
            "cuttlefish/eliza-german",
            "Ich bin unzufrieden mit meinem Server.",
            "deinem Server",
        ),
        (
            FrenchElizaStrategy(),
            "cuttlefish/eliza-french",
            "Je suis inquiet pour mon serveur.",
            "votre serveur",
        ),
    ],
)
async def test_localized_eliza_reflects_and_is_deterministic(
    strategy, model: str, message: str, expected: str
) -> None:
    context = CompletionContext(
        request_id="req",
        model=model,
        messages=(NormalizedMessage("user", message),),
        tools=(),
        tool_choice=None,
        response_format=None,
        seed=11,
        max_output_tokens=None,
        stop_sequences=(),
        metadata={},
    )
    first = await strategy.complete(context, {})
    second = await strategy.complete(context, {})
    assert first == second
    assert expected in (first.content or "")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("strategy", "model", "expected"),
    [
        (GermanElizaStrategy(), "cuttlefish/eliza-german", "Worüber möchtest du sprechen?"),
        (FrenchElizaStrategy(), "cuttlefish/eliza-french", "De quoi souhaitez-vous parler ?"),
    ],
)
async def test_localized_eliza_has_localized_empty_response(
    strategy, model: str, expected: str
) -> None:
    context = CompletionContext(
        request_id="req",
        model=model,
        messages=(NormalizedMessage("user", ""),),
        tools=(),
        tool_choice=None,
        response_format=None,
        seed=2,
        max_output_tokens=None,
        stop_sequences=(),
        metadata={},
    )
    assert (await strategy.complete(context, {})).content == expected


def test_configuration_precedence_and_custom_model(tmp_path) -> None:
    config = tmp_path / "cuttlefish.yaml"
    config.write_text(
        """
server:
  port: 7000
  default_model: cuttlefish/custom
models:
  cuttlefish/custom:
    strategy: fixed
    config:
      content: configured
""",
        encoding="utf-8",
    )
    settings = load_settings(
        config_path=config,
        environ={"CUTTLEFISH_PORT": "7001"},
        cli_overrides={"port": 7002},
    )
    assert settings.port == 7002
    assert ModelRegistry.from_settings(settings).get("cuttlefish/custom") is not None


def test_bearer_token_configuration_from_environment_and_yaml(tmp_path) -> None:
    config = tmp_path / "authenticated.yaml"
    config.write_text("server:\n  bearer_token: yaml-secret\n", encoding="utf-8")
    from_yaml = load_settings(config_path=config, environ={})
    assert from_yaml.authentication_enabled
    assert from_yaml.accepted_bearer_tokens == ("yaml-secret",)
    from_environment = load_settings(
        config_path=config,
        environ={"CUTTLEFISH_BEARER_TOKEN": "environment-secret"},
    )
    assert from_environment.bearer_token == "environment-secret"
    with pytest.raises(ValueError, match="must not be empty"):
        load_settings(environ={"CUTTLEFISH_BEARER_TOKEN": ""})


def test_invalid_configuration_fails_fast(tmp_path) -> None:
    config = tmp_path / "bad.yaml"
    config.write_text("models:\n  bad:\n    strategy: missing\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unknown strategy"):
        ModelRegistry.from_settings(load_settings(config_path=config, environ={}))


def test_localized_slow_models_share_timing_and_use_matching_strategies() -> None:
    registry = ModelRegistry.from_settings(Settings())
    expected = {
        "cuttlefish/eliza-slow": "eliza",
        "cuttlefish/eliza-slow-german": "eliza_german",
        "cuttlefish/eliza-slow-french": "eliza_french",
    }
    for model_id, strategy_name in expected.items():
        scenario = registry.get(model_id)
        assert scenario is not None
        assert scenario.strategy_name == strategy_name
        assert scenario.timing.first_token_delay_ms == 500
        assert scenario.timing.inter_chunk_delay_ms == 50
    assert registry.get("cuttlefish/slow") is None


@pytest.mark.asyncio
async def test_seeded_jitter_and_scripted_tool_calls_are_deterministic() -> None:
    settings = Settings(
        deterministic=True,
        model_definitions={
            "cuttlefish/jitter": {
                "strategy": "fixed",
                "config": {"content": "jitter"},
                "timing": {
                    "first_token_delay_ms": 20,
                    "inter_chunk_delay_ms": 20,
                    "jitter_ms": 5,
                },
            }
        },
    )
    runtime = DefaultRuntimeProvider(deterministic=True)
    engine = CompletionEngine(settings, ModelRegistry.from_settings(settings), runtime)
    request = ChatCompletionRequest.model_validate(
        {
            "model": "cuttlefish/jitter",
            "messages": [{"role": "user", "content": "same"}],
            "seed": 9,
        }
    )
    first = await engine.plan(request, request_id="req")
    second = await engine.plan(request, request_id="req")
    assert first.timing == second.timing
    assert 15 <= first.timing.first_token_delay_ms <= 25

    context = CompletionContext(
        request_id="req",
        model="cuttlefish/scripted",
        messages=(NormalizedMessage("user", "Lookup"),),
        tools=(),
        tool_choice=None,
        response_format=None,
        seed=1,
        max_output_tokens=None,
        stop_sequences=(),
        metadata={"tool_call_id": "call_mock_scripted"},
    )
    result = await ScriptedStrategy().complete(
        context,
        {
            "steps": [
                {
                    "exact": "Lookup",
                    "tool_call": {
                        "name": "lookup_order",
                        "arguments": {"order_id": "ORD-123"},
                    },
                }
            ]
        },
    )
    assert result.finish_reason == "tool_calls"
    assert result.tool_calls[0].arguments == '{"order_id":"ORD-123"}'
