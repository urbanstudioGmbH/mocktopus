from __future__ import annotations

import json

import httpx
import pytest
from openai import AsyncOpenAI, NotFoundError, RateLimitError

from cuttlefish.app import create_app
from cuttlefish.config import Settings


@pytest.mark.sdk
@pytest.mark.asyncio
async def test_official_sdk_nonstream_stream_tools_models_and_error() -> None:
    transport = httpx.ASGITransport(app=create_app(Settings(deterministic=True)))
    async with httpx.AsyncClient(transport=transport, base_url="http://cuttlefish") as http_client:
        sdk = AsyncOpenAI(
            base_url="http://cuttlefish/v1",
            api_key="cuttlefish",
            http_client=http_client,
            max_retries=0,
        )
        completion = await sdk.chat.completions.create(
            model="cuttlefish/echo",
            messages=[{"role": "user", "content": "SDK boundary"}],
        )
        assert completion.choices[0].message.content == "SDK boundary"

        stream = await sdk.chat.completions.create(
            model="cuttlefish/echo",
            messages=[{"role": "user", "content": "streamed"}],
            stream=True,
            stream_options={"include_usage": True},
        )
        text = ""
        final_usage = None
        async for chunk in stream:
            if chunk.choices:
                text += chunk.choices[0].delta.content or ""
            if chunk.usage:
                final_usage = chunk.usage
        assert text == "streamed"
        assert final_usage and final_usage.total_tokens > 0

        tool = await sdk.chat.completions.create(
            model="cuttlefish/tool-call",
            messages=[{"role": "user", "content": "Call it"}],
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "lookup_order",
                        "description": "Look up an order",
                        "parameters": {
                            "type": "object",
                            "properties": {"order_id": {"type": "string"}},
                            "required": ["order_id"],
                        },
                    },
                }
            ],
            tool_choice="required",
        )
        parsed_call = tool.choices[0].message.tool_calls
        assert parsed_call and parsed_call[0].function.name == "lookup_order"
        assert json.loads(parsed_call[0].function.arguments) == {"order_id": "mock-id"}

        models = await sdk.models.list()
        assert any(model.id == "cuttlefish/eliza" for model in models.data)
        assert any(model.id == "cuttlefish/eliza-german" for model in models.data)
        assert any(model.id == "cuttlefish/eliza-french" for model in models.data)

        with pytest.raises(NotFoundError):
            await sdk.chat.completions.create(
                model="missing", messages=[{"role": "user", "content": "x"}]
            )
        with pytest.raises(RateLimitError):
            await sdk.chat.completions.create(
                model="cuttlefish/error-429", messages=[{"role": "user", "content": "x"}]
            )
