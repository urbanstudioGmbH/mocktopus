from __future__ import annotations

import json

import httpx
import pytest

from cuttlefish.app import create_app
from cuttlefish.config import Settings


@pytest.mark.asyncio
async def test_health_readiness_and_model_discovery(client: httpx.AsyncClient) -> None:
    assert (await client.get("/health")).json() == {"status": "ok"}
    assert (await client.get("/ready")).json() == {"status": "ok"}
    response = await client.get("/v1/models")
    assert response.status_code == 200
    body = response.json()
    assert body["object"] == "list"
    ids = {model["id"] for model in body["data"]}
    assert {
        "cuttlefish/eliza",
        "cuttlefish/eliza-german",
        "cuttlefish/eliza-french",
        "cuttlefish/eliza-slow",
        "cuttlefish/eliza-slow-german",
        "cuttlefish/eliza-slow-french",
        "cuttlefish/echo",
        "cuttlefish/tool-call",
    } <= ids
    model = await client.get("/v1/models/cuttlefish/eliza")
    assert model.json()["owned_by"] == "cuttlefish"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "message", "language_marker"),
    [
        ("cuttlefish/eliza-german", "Ich fühle mich nervös.", "dich"),
        ("cuttlefish/eliza-french", "Je me sens nerveux.", "vous"),
    ],
)
async def test_localized_eliza_stream_matches_nonstream(
    client: httpx.AsyncClient, model: str, message: str, language_marker: str
) -> None:
    request = {"model": model, "messages": [{"role": "user", "content": message}]}
    normal = (await client.post("/v1/chat/completions", json=request)).json()
    expected = normal["choices"][0]["message"]["content"]
    assert language_marker in expected
    streamed = await client.post("/v1/chat/completions", json={**request, "stream": True})
    chunks = [json.loads(value) for value in parse_sse(streamed) if value != "[DONE]"]
    reconstructed = "".join(
        chunk["choices"][0]["delta"].get("content", "") for chunk in chunks if chunk["choices"]
    )
    assert reconstructed == expected


@pytest.mark.asyncio
async def test_non_streaming_echo_protocol(client: httpx.AsyncClient, echo_request) -> None:
    response = await client.post("/v1/chat/completions", json=echo_request)
    assert response.status_code == 200
    assert response.headers["x-cuttlefish-model"] == "cuttlefish/echo"
    assert response.headers["x-cuttlefish-request-id"].startswith("req_cuttlefish_")
    body = response.json()
    assert body["object"] == "chat.completion"
    assert body["choices"][0]["message"] == {
        "role": "assistant",
        "content": "Hello, 🐙!",
        "refusal": None,
    }
    assert body["choices"][0]["finish_reason"] == "stop"
    assert body["usage"]["total_tokens"] > 0
    assert body["system_fingerprint"] == "fp_cuttlefish"


def parse_sse(response: httpx.Response) -> list[str]:
    return [line[6:] for line in response.text.splitlines() if line.startswith("data: ")]


@pytest.mark.asyncio
async def test_stream_reconstructs_non_stream_and_emits_usage(client, echo_request) -> None:
    normal = (await client.post("/v1/chat/completions", json=echo_request)).json()
    streamed_request = {**echo_request, "stream": True, "stream_options": {"include_usage": True}}
    response = await client.post("/v1/chat/completions", json=streamed_request)
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["x-accel-buffering"] == "no"
    events = parse_sse(response)
    assert events[-1] == "[DONE]"
    assert events.count("[DONE]") == 1
    chunks = [json.loads(event) for event in events[:-1]]
    assert all(chunk["id"] == chunks[0]["id"] for chunk in chunks)
    content = "".join(
        chunk["choices"][0]["delta"].get("content", "") for chunk in chunks if chunk["choices"]
    )
    assert content == normal["choices"][0]["message"]["content"]
    assert chunks[-1]["choices"] == []
    assert chunks[-1]["usage"] == normal["usage"]


@pytest.mark.asyncio
async def test_stop_length_json_and_text_parts(client) -> None:
    stopped = await client.post(
        "/v1/chat/completions",
        json={
            "model": "cuttlefish/echo",
            "messages": [{"role": "user", "content": "before STOP after"}],
            "stop": "STOP",
        },
    )
    assert stopped.json()["choices"][0]["message"]["content"] == "before "
    length = await client.post(
        "/v1/chat/completions",
        json={
            "model": "cuttlefish/echo",
            "messages": [{"role": "user", "content": "abcdefghijk"}],
            "max_completion_tokens": 2,
        },
    )
    assert length.json()["choices"][0]["finish_reason"] == "length"
    assert length.json()["choices"][0]["message"]["content"] == "abcdefgh"
    json_response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "cuttlefish/echo",
            "messages": [{"role": "user", "content": [{"type": "text", "text": "hello"}]}],
            "response_format": {"type": "json_object"},
        },
    )
    assert json.loads(json_response.json()["choices"][0]["message"]["content"]) == {
        "response": "hello"
    }


TOOL_REQUEST = {
    "model": "cuttlefish/tool-call",
    "messages": [{"role": "user", "content": "Weather?"}],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string"},
                        "units": {"type": "string", "enum": ["metric", "imperial"]},
                        "days": {"type": "integer"},
                    },
                    "required": ["city", "units", "days"],
                },
            },
        }
    ],
    "tool_choice": "required",
}


@pytest.mark.asyncio
async def test_tool_call_nonstream_and_stream(client) -> None:
    response = await client.post("/v1/chat/completions", json=TOOL_REQUEST)
    choice = response.json()["choices"][0]
    assert choice["finish_reason"] == "tool_calls"
    call = choice["message"]["tool_calls"][0]
    assert call["function"]["name"] == "get_weather"
    assert json.loads(call["function"]["arguments"]) == {
        "city": "Mock City",
        "days": 1,
        "units": "metric",
    }
    stream = await client.post("/v1/chat/completions", json={**TOOL_REQUEST, "stream": True})
    chunks = [json.loads(value) for value in parse_sse(stream) if value != "[DONE]"]
    tool_deltas = [
        call
        for chunk in chunks
        for choice in chunk["choices"]
        for call in choice["delta"].get("tool_calls", [])
    ]
    arguments = "".join(delta.get("function", {}).get("arguments", "") for delta in tool_deltas)
    assert json.loads(arguments) == {"city": "Mock City", "days": 1, "units": "metric"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "model,status", [("error-401", 401), ("error-429", 429), ("error-500", 500), ("error-503", 503)]
)
async def test_builtin_faults(client, model: str, status: int) -> None:
    response = await client.post(
        "/v1/chat/completions",
        json={"model": f"cuttlefish/{model}", "messages": [{"role": "user", "content": "fail"}]},
    )
    assert response.status_code == status
    assert set(response.json()) == {"error"}
    assert response.json()["error"]["code"]


@pytest.mark.asyncio
async def test_broken_stream_is_interrupted(client) -> None:
    response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "cuttlefish/broken-stream",
            "stream": True,
            "messages": [{"role": "user", "content": "break"}],
        },
    )
    assert "data: " in response.text
    assert "data: [DONE]" not in response.text


@pytest.mark.asyncio
async def test_all_public_errors_are_normalized(client) -> None:
    invalid_json = await client.post(
        "/v1/chat/completions", content=b"{", headers={"content-type": "application/json"}
    )
    assert set(invalid_json.json()) == {"error"}
    missing = await client.post("/v1/chat/completions", json={"model": "x", "messages": []})
    assert missing.status_code == 400
    assert set(missing.json()) == {"error"}
    unknown = await client.post(
        "/v1/chat/completions",
        json={"model": "missing", "messages": [{"role": "user", "content": "x"}]},
    )
    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "model_not_found"
    invalid_tool_choice = await client.post(
        "/v1/chat/completions",
        json={
            "model": "cuttlefish/tool-call",
            "messages": [{"role": "user", "content": "x"}],
            "tool_choice": "sometimes",
        },
    )
    assert invalid_tool_choice.status_code == 400
    assert set(invalid_tool_choice.json()) == {"error"}


@pytest.mark.asyncio
async def test_strict_diagnostic_auth_and_limits() -> None:
    strict_app = create_app(Settings(strictness="strict", deterministic=True))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=strict_app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/v1/chat/completions",
            json={
                "model": "cuttlefish/echo",
                "messages": [{"role": "user", "content": "x"}],
                "future": True,
            },
        )
        assert response.json()["error"]["code"] == "unsupported_parameter"
    auth_app = create_app(Settings(require_api_key=True, api_keys=("secret",), deterministic=True))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=auth_app), base_url="http://test"
    ) as client:
        assert (await client.get("/health")).status_code == 200
        unauthenticated = await client.post(
            "/v1/chat/completions",
            json={
                "model": "cuttlefish/echo",
                "messages": [{"role": "user", "content": "x"}],
            },
        )
        assert unauthenticated.status_code == 401
        authenticated = await client.get("/v1/models", headers={"Authorization": "Bearer secret"})
        assert authenticated.status_code == 200
    limit_app = create_app(Settings(max_messages=1, deterministic=True))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=limit_app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/v1/chat/completions",
            json={
                "model": "cuttlefish/echo",
                "messages": [{"role": "user", "content": "a"}, {"role": "user", "content": "b"}],
            },
        )
        assert response.json()["error"]["code"] == "request_limit_exceeded"


@pytest.mark.asyncio
async def test_server_bearer_token_protects_all_v1_routes() -> None:
    auth_app = create_app(Settings(bearer_token="cuttlefish-secret", deterministic=True))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=auth_app), base_url="http://test"
    ) as client:
        assert (await client.get("/health")).status_code == 200
        assert (await client.get("/ready")).status_code == 200
        for headers in (
            {},
            {"Authorization": "Basic cuttlefish-secret"},
            {"Authorization": "Bearer wrong"},
            {"Authorization": "Bearer"},
        ):
            denied = await client.get("/v1/models", headers=headers)
            assert denied.status_code == 401
            assert denied.headers["www-authenticate"] == "Bearer"
            assert denied.json()["error"]["type"] == "authentication_error"
        authorized = {"Authorization": "Bearer cuttlefish-secret"}
        models = await client.get("/v1/models", headers=authorized)
        assert models.status_code == 200
        completion = await client.post(
            "/v1/chat/completions",
            headers=authorized,
            json={
                "model": "cuttlefish/echo",
                "messages": [{"role": "user", "content": "authenticated"}],
            },
        )
        assert completion.status_code == 200
        assert completion.json()["choices"][0]["message"]["content"] == "authenticated"
