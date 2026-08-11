from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

FinishReason = Literal["stop", "length", "tool_calls"]


@dataclass(frozen=True, slots=True)
class NormalizedMessage:
    role: str
    content: str | None
    name: str | None = None
    tool_call_id: str | None = None
    tool_calls: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    name: str
    description: str | None
    parameters: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class CompletionContext:
    request_id: str
    model: str
    messages: tuple[NormalizedMessage, ...]
    tools: tuple[ToolDefinition, ...]
    tool_choice: str | Mapping[str, Any] | None
    response_format: Mapping[str, Any] | None
    seed: int
    max_output_tokens: int | None
    stop_sequences: tuple[str, ...]
    metadata: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class GeneratedToolCall:
    id: str
    name: str
    arguments: str


@dataclass(frozen=True, slots=True)
class CompletionResult:
    content: str | None
    tool_calls: tuple[GeneratedToolCall, ...] = ()
    finish_reason: FinishReason = "stop"
    annotations: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Usage:
    prompt_tokens: int
    completion_tokens: int

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def as_dict(self) -> dict[str, int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass(frozen=True, slots=True)
class TimingProfile:
    request_delay_ms: int = 0
    first_token_delay_ms: int = 0
    inter_chunk_delay_ms: int = 0
    final_chunk_delay_ms: int = 0
    jitter_ms: int = 0
    maximum_duration_ms: int = 30_000


@dataclass(frozen=True, slots=True)
class FaultProfile:
    type: str
    status: int | None = None
    error_type: str | None = None
    code: str | None = None
    message: str | None = None
    headers: Mapping[str, str] = field(default_factory=dict)
    after_chunks: int | None = None


@dataclass(frozen=True, slots=True)
class ModelScenario:
    id: str
    strategy_name: str
    strategy_config: Mapping[str, Any] = field(default_factory=dict)
    timing: TimingProfile = field(default_factory=TimingProfile)
    fault: FaultProfile | None = None


@dataclass(frozen=True, slots=True)
class ResponsePlan:
    completion_id: str
    created: int
    model: str
    result: CompletionResult
    usage: Usage
    timing: TimingProfile
    fault: FaultProfile | None
    chunker: str = "word"
    chunk_size: int = 8
    chunk_pattern: tuple[int, ...] = ()


class ResponseStrategy(Protocol):
    name: str

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult: ...
