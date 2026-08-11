from __future__ import annotations

import json
import random
from dataclasses import replace
from typing import Any

from cuttlefish.config import Settings
from cuttlefish.domain import (
    CompletionContext,
    CompletionResult,
    NormalizedMessage,
    ResponsePlan,
    ToolDefinition,
)
from cuttlefish.errors import CuttlefishError
from cuttlefish.ids import RuntimeProvider, stable_digest, stable_seed
from cuttlefish.protocol import ChatCompletionRequest
from cuttlefish.registry import ModelRegistry
from cuttlefish.strategies import strategy_for
from cuttlefish.usage import estimate_usage


def _message_text(content: str | list[dict[str, Any]] | None, strictness: str) -> str | None:
    if content is None or isinstance(content, str):
        return content
    text: list[str] = []
    unsupported: list[str] = []
    for part in content:
        if part.get("type") == "text" and isinstance(part.get("text"), str):
            text.append(part["text"])
        else:
            unsupported.append(str(part.get("type", "unknown")))
    if unsupported and strictness == "strict":
        raise CuttlefishError(
            f"Unsupported content part type(s): {', '.join(unsupported)}.",
            param="messages",
            code="unsupported_content_type",
        )
    return "".join(text)


def request_fingerprint(request: ChatCompletionRequest) -> dict[str, Any]:
    return request.model_dump(mode="json", exclude_none=True, exclude={"stream", "stream_options"})


def apply_post_processing(
    result: CompletionResult,
    *,
    stop_sequences: tuple[str, ...],
    max_tokens: int | None,
    max_characters: int,
) -> CompletionResult:
    if result.content is None:
        return result
    content = result.content
    cut = len(content)
    for stop in stop_sequences:
        index = content.find(stop)
        if index >= 0:
            cut = min(cut, index)
    finish = result.finish_reason
    budget = max_characters
    if max_tokens is not None:
        budget = min(budget, max_tokens * 4)
    if cut > budget:
        cut = budget
        finish = "length"
    return replace(result, content=content[:cut], finish_reason=finish)


class CompletionEngine:
    def __init__(
        self, settings: Settings, registry: ModelRegistry, runtime: RuntimeProvider
    ) -> None:
        self.settings = settings
        self.registry = registry
        self.runtime = runtime

    async def plan(
        self,
        request: ChatCompletionRequest,
        *,
        request_id: str,
        scenario_override: str | None = None,
    ) -> ResponsePlan:
        model_id = scenario_override or request.model
        scenario = self.registry.get(model_id)
        if scenario is None:
            raise CuttlefishError(
                f"The model '{model_id}' does not exist.",
                status=404,
                param="model",
                code="model_not_found",
            )
        fingerprint = request_fingerprint(request)
        digest = stable_digest(fingerprint)
        effective_seed = (
            request.seed
            if request.seed is not None
            else stable_seed(fingerprint, self.settings.default_seed)
        )
        messages = tuple(
            NormalizedMessage(
                role=message.role,
                content=_message_text(message.content, self.settings.strictness),
                name=message.name,
                tool_call_id=message.tool_call_id,
                tool_calls=tuple(message.tool_calls or ()),
            )
            for message in request.messages
        )
        tools = tuple(
            ToolDefinition(
                name=tool.function.name,
                description=tool.function.description,
                parameters=tool.function.parameters,
            )
            for tool in request.tools
        )
        stop = (request.stop,) if isinstance(request.stop, str) else tuple(request.stop or ())
        context = CompletionContext(
            request_id=request_id,
            model=model_id,
            messages=messages,
            tools=tools,
            tool_choice=request.tool_choice,
            response_format=request.response_format,
            seed=effective_seed,
            max_output_tokens=request.max_completion_tokens or request.max_tokens,
            stop_sequences=stop,
            metadata={
                "max_tool_schema_depth": self.settings.max_tool_schema_depth,
                "tool_call_id": self.runtime.tool_call_id(digest, 0),
            },
        )
        result = await strategy_for(scenario.strategy_name).complete(
            context, scenario.strategy_config
        )
        if (
            request.response_format
            and request.response_format.get("type") == "json_object"
            and result.content is not None
        ):
            try:
                json.loads(result.content)
            except json.JSONDecodeError:
                result = replace(
                    result,
                    content=json.dumps(
                        {"response": result.content}, separators=(",", ":"), ensure_ascii=False
                    ),
                )
        result = apply_post_processing(
            result,
            stop_sequences=stop,
            max_tokens=context.max_output_tokens,
            max_characters=self.settings.max_output_characters,
        )
        usage = estimate_usage(context, result)
        timing = replace(
            scenario.timing,
            first_token_delay_ms=scenario.timing.first_token_delay_ms
            or self.settings.first_token_delay_ms,
            inter_chunk_delay_ms=scenario.timing.inter_chunk_delay_ms
            or self.settings.inter_chunk_delay_ms,
        )
        if timing.jitter_ms:
            rng = random.Random(effective_seed)
            jitter = timing.jitter_ms
            timing = replace(
                timing,
                request_delay_ms=max(0, timing.request_delay_ms + rng.randint(-jitter, jitter)),
                first_token_delay_ms=max(
                    0, timing.first_token_delay_ms + rng.randint(-jitter, jitter)
                ),
                inter_chunk_delay_ms=max(
                    0, timing.inter_chunk_delay_ms + rng.randint(-jitter, jitter)
                ),
                final_chunk_delay_ms=max(
                    0, timing.final_chunk_delay_ms + rng.randint(-jitter, jitter)
                ),
            )
        return ResponsePlan(
            completion_id=self.runtime.completion_id(digest),
            created=self.runtime.created(digest),
            model=request.model,
            result=result,
            usage=usage,
            timing=timing,
            fault=scenario.fault,
            chunker=self.settings.chunker,
            chunk_size=self.settings.chunk_size,
        )


def response_body(plan: ResponsePlan) -> dict[str, Any]:
    message: dict[str, Any] = {
        "role": "assistant",
        "content": plan.result.content,
        "refusal": None,
    }
    if plan.result.tool_calls:
        message["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.name, "arguments": call.arguments},
            }
            for call in plan.result.tool_calls
        ]
    return {
        "id": plan.completion_id,
        "object": "chat.completion",
        "created": plan.created,
        "model": plan.model,
        "choices": [
            {
                "index": 0,
                "message": message,
                "logprobs": None,
                "finish_reason": plan.result.finish_reason,
            }
        ],
        "usage": plan.usage.as_dict(),
        "system_fingerprint": "fp_cuttlefish",
    }
