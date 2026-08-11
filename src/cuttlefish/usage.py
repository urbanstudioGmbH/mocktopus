from __future__ import annotations

import math
from typing import Any

from cuttlefish.domain import CompletionContext, CompletionResult, Usage


def estimate_text(text: str) -> int:
    return max(1, math.ceil(len(text) / 4))


def estimate_usage(context: CompletionContext, result: CompletionResult) -> Usage:
    prompt = 2
    for message in context.messages:
        prompt += 4 + estimate_text(message.content or "")
    for tool in context.tools:
        prompt += 6 + estimate_text(tool.name) + estimate_text(_canonical(tool.parameters))
    completion_text = result.content or "".join(call.arguments for call in result.tool_calls)
    completion = estimate_text(completion_text)
    return Usage(prompt_tokens=prompt, completion_tokens=completion)


def _canonical(value: Any) -> str:
    import json

    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
