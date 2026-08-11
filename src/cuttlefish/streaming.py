from __future__ import annotations

import asyncio
import json
import re
from collections.abc import AsyncIterator
from typing import Any, Protocol

from cuttlefish.domain import ResponsePlan


def chunk_text(
    text: str,
    strategy: str = "word",
    *,
    size: int = 8,
    pattern: tuple[int, ...] = (),
) -> list[str]:
    if not text:
        return []
    if strategy == "whole":
        return [text]
    if strategy == "character":
        return list(text)
    if strategy == "fixed":
        width = max(1, size)
        return [text[index : index + width] for index in range(0, len(text), width)]
    if strategy == "pattern":
        widths = pattern or (1, 3, 2, 5)
        chunks: list[str] = []
        index = 0
        position = 0
        while position < len(text):
            width = max(1, widths[index % len(widths)])
            chunks.append(text[position : position + width])
            position += width
            index += 1
        return chunks
    return re.findall(r"\S+\s*|\s+", text, re.UNICODE)


def _chunk(
    plan: ResponsePlan, choices: list[dict[str, Any]], usage: dict[str, int] | None = None
) -> dict[str, Any]:
    return {
        "id": plan.completion_id,
        "object": "chat.completion.chunk",
        "created": plan.created,
        "model": plan.model,
        "system_fingerprint": "fp_cuttlefish",
        "choices": choices,
        "usage": usage,
    }


def stream_objects(plan: ResponsePlan, *, include_usage: bool) -> list[dict[str, Any]]:
    objects = [
        _chunk(
            plan,
            [
                {
                    "index": 0,
                    "delta": {"role": "assistant", "content": ""},
                    "logprobs": None,
                    "finish_reason": None,
                }
            ],
        )
    ]
    if plan.result.tool_calls:
        for tool_index, call in enumerate(plan.result.tool_calls):
            fragments = chunk_text(call.arguments, "fixed", size=max(1, plan.chunk_size))
            first = fragments.pop(0) if fragments else ""
            objects.append(
                _chunk(
                    plan,
                    [
                        {
                            "index": 0,
                            "delta": {
                                "tool_calls": [
                                    {
                                        "index": tool_index,
                                        "id": call.id,
                                        "type": "function",
                                        "function": {"name": call.name, "arguments": first},
                                    }
                                ]
                            },
                            "logprobs": None,
                            "finish_reason": None,
                        }
                    ],
                )
            )
            for fragment in fragments:
                objects.append(
                    _chunk(
                        plan,
                        [
                            {
                                "index": 0,
                                "delta": {
                                    "tool_calls": [
                                        {"index": tool_index, "function": {"arguments": fragment}}
                                    ]
                                },
                                "logprobs": None,
                                "finish_reason": None,
                            }
                        ],
                    )
                )
    else:
        for fragment in chunk_text(
            plan.result.content or "",
            plan.chunker,
            size=plan.chunk_size,
            pattern=plan.chunk_pattern,
        ):
            objects.append(
                _chunk(
                    plan,
                    [
                        {
                            "index": 0,
                            "delta": {"content": fragment},
                            "logprobs": None,
                            "finish_reason": None,
                        }
                    ],
                )
            )
    objects.append(
        _chunk(
            plan,
            [
                {
                    "index": 0,
                    "delta": {},
                    "logprobs": None,
                    "finish_reason": plan.result.finish_reason,
                }
            ],
        )
    )
    if include_usage:
        objects.append(_chunk(plan, [], plan.usage.as_dict()))
    return objects


def sse_data(value: Any) -> bytes:
    if value == "[DONE]":
        return b"data: [DONE]\n\n"
    return f"data: {json.dumps(value, separators=(',', ':'), ensure_ascii=False)}\n\n".encode()


class DisconnectProbe(Protocol):
    async def is_disconnected(self) -> bool: ...


async def generate_sse(
    plan: ResponsePlan,
    *,
    include_usage: bool,
    request: DisconnectProbe,
) -> AsyncIterator[bytes]:
    objects = stream_objects(plan, include_usage=include_usage)
    if plan.fault and plan.fault.type == "disconnect_before_first_event":
        return
    started = asyncio.get_running_loop().time()
    if plan.timing.first_token_delay_ms:
        await asyncio.sleep(plan.timing.first_token_delay_ms / 1000)
    emitted = 0
    for index, obj in enumerate(objects):
        if await request.is_disconnected():
            return
        fault = plan.fault
        if (
            fault
            and fault.type in {"disconnect_after_chunks", "omit_done"}
            and fault.after_chunks is not None
            and emitted >= fault.after_chunks
        ):
            return
        if fault and fault.type == "invalid_json_event" and emitted == (fault.after_chunks or 1):
            yield b"data: {not-json}\n\n"
            emitted += 1
            continue
        if fault and fault.type == "truncated_json_event" and emitted == (fault.after_chunks or 1):
            yield b'data: {"id":"truncated"\n\n'
            return
        yield sse_data(obj)
        emitted += 1
        if index + 1 < len(objects) and plan.timing.inter_chunk_delay_ms:
            await asyncio.sleep(plan.timing.inter_chunk_delay_ms / 1000)
        if (asyncio.get_running_loop().time() - started) * 1000 >= plan.timing.maximum_duration_ms:
            return
    if plan.timing.final_chunk_delay_ms:
        await asyncio.sleep(plan.timing.final_chunk_delay_ms / 1000)
    if not (plan.fault and plan.fault.type == "omit_done"):
        yield sse_data("[DONE]")
        if plan.fault and plan.fault.type == "duplicate_terminal_chunk":
            yield sse_data("[DONE]")
