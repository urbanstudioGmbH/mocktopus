# Cuttlefish

## Project Constitution and Implementation Plan

**Status:** Initial implementation specification  
**Primary audience:** Coding agents, maintainers, contributors, and integrators  
**Initial implementation language:** Python 3.12+  
**Primary deployment form:** OCI container  
**Primary compatibility target:** OpenAI Chat Completions API  

> **Ten limbs. Zero parameters.**

---

## 1. Executive Summary

Cuttlefish is a lightweight, deterministic, OpenAI-compatible mock server for developing and testing LLM integrations without requiring an actual language model, GPU, external API, network access, or token expenditure.

Cuttlefish does not attempt to emulate model intelligence. It emulates the observable API behavior that software surrounding an LLM depends upon:

- request validation;
- normal and streamed chat completions;
- assistant messages;
- tool calls;
- structured response fixtures;
- model discovery;
- token usage metadata;
- response latency;
- cancellation and disconnect handling;
- standard API errors;
- malformed or interrupted streams for resilience testing;
- deterministic conversational behavior for interactive smoke tests.

The default response strategy is an ELIZA-inspired conversational engine. This makes the service pleasant and convincing enough for manual interaction while remaining small, deterministic, offline, and computationally trivial. ELIZA is not the architectural center of Cuttlefish. It is one response strategy among several.

The architectural center is a protocol simulator with pluggable scenarios and response strategies.

Cuttlefish should be usable within seconds:

```bash
docker run --rm -p 8000:8000 ghcr.io/<owner>/cuttlefish
```

An OpenAI-compatible client can then use:

```text
http://localhost:8000/v1
```

The first release should be deliberately small, dependable, transparent, and easy to extend. It should favor exact behavior, readable code, deterministic tests, and excellent documentation over abstraction density or speculative features.

---

## 2. Project Identity

### 2.1 Name

The project name is **Cuttlefish**.

The canonical identifiers are:

- project name: `Cuttlefish`;
- Python package: `cuttlefish`;
- CLI command: `cuttlefish`;
- default container name: `cuttlefish`;
- default synthetic model namespace: `cuttlefish/*`.

### 2.2 One-sentence description

> Cuttlefish is a deterministic OpenAI-compatible mock LLM server for testing chat completions, streaming, tool calls, latency, and failure handling without running a model.

### 2.3 Tagline

> Ten limbs. Zero parameters.

### 2.4 Core promise

A developer should be able to point an existing OpenAI Chat Completions integration at Cuttlefish and exercise the surrounding application without changing the application architecture or provisioning inference infrastructure.

### 2.5 Personality

Cuttlefish may have a playful public identity, documentation style, mascot, and default conversational behavior. Its runtime behavior, protocol implementation, test suite, and error handling must remain precise and professional.

The joke belongs on the shell. The machinery inside must be boring in the best possible way.

---

## 3. Problem Statement

LLM integrations commonly depend on an operational model endpoint during development and testing. This creates avoidable problems:

- integration tests incur token costs;
- tests become dependent on external services;
- CI requires secrets and network access;
- GPU-backed local infrastructure is expensive and operationally heavy;
- model output is nondeterministic;
- test failures can be caused by model behavior rather than integration behavior;
- slow generation makes test suites slow;
- failure paths are difficult to reproduce consistently;
- streaming edge cases are cumbersome to provoke with real providers;
- tool-call output may vary between runs;
- frontend and voice-pipeline developers may need a functional endpoint before inference infrastructure exists.

Conventional unit mocks help inside one codebase but do not adequately test the actual HTTP boundary, client SDK, streaming parser, reverse proxy, container network, retry logic, or distributed integration.

Cuttlefish solves this by providing a standalone process that behaves like a small subset of the OpenAI API while performing no inference.

---

## 4. Mission

Cuttlefish exists to make LLM integration development and testing:

- cheap;
- deterministic;
- offline-capable;
- fast;
- portable;
- observable;
- failure-testable;
- language-agnostic;
- independent of model availability.

Its purpose is not to evaluate prompts, model quality, factual accuracy, safety behavior, reasoning, or semantic correctness.

---

## 5. Design Principles

### 5.1 Simulate the contract, not the intelligence

Cuttlefish must reproduce API shapes, stream mechanics, timing behavior, tool-call envelopes, and errors. It must never claim that its generated content approximates an actual model in quality or semantics.

### 5.2 Determinism by default

The same effective request, configuration, scenario, and seed should produce the same result. Tests must not become flaky because the mock felt lyrical on Tuesday.

### 5.3 Useful defaults, explicit control

A zero-configuration launch must work immediately. Advanced behavior should be selectable through documented model aliases, request extensions, configuration files, or administrative controls.

### 5.4 Compatibility before completeness

Cuttlefish should accurately support a useful subset of the OpenAI Chat Completions API. Unsupported fields should be handled intentionally. The project must not chase the entire OpenAI platform surface in the first release.

### 5.5 One canonical internal response

Streaming and non-streaming responses must be two serializations of one internal completion result. They must not be implemented as separate response engines.

### 5.6 Small dependency surface

The runtime should use a modest set of well-understood Python dependencies. It must not depend on PyTorch, Transformers, CUDA, model files, databases, Redis, message brokers, or external services.

### 5.7 Stateless core

The server should derive a response from the supplied message history. It should not require server-side conversation storage for ordinary operation.

Optional scenario state may be introduced later, but it must be isolated and disabled by default.

### 5.8 Extensibility through explicit interfaces

Response strategies, scenario selection, chunking, token estimation, and fault behavior should be replaceable behind small interfaces. Extensibility must not produce a plugin framework cathedral in version 0.1.

### 5.9 Test the ugly paths

Cuttlefish is most valuable when it can consistently reproduce the behavior real integrations least enjoy encountering: rate limits, malformed payloads, delayed first tokens, partial tool calls, abrupt disconnects, and other protocol swamp creatures.

### 5.10 Transparent fakery

Generated IDs, model names, headers, logs, and documentation should make clear that the service is Cuttlefish. It should not impersonate OpenAI operationally or obscure the fact that it is a test double.

---

## 6. Scope

### 6.1 Version 0.1 scope

The first stable implementation must include:

- `GET /health`;
- `GET /ready`;
- `GET /v1/models`;
- `GET /v1/models/{model}`;
- `POST /v1/chat/completions`;
- non-streaming chat completions;
- SSE streaming chat completions;
- text assistant responses;
- ELIZA response strategy;
- echo response strategy;
- fixed response strategy;
- scripted fixture strategy;
- deterministic tool-call strategy;
- approximate token usage reporting;
- configurable first-token and inter-chunk delay;
- deterministic seeding;
- OpenAI-shaped errors;
- selected HTTP failure scenarios;
- stream interruption scenarios;
- CLI configuration;
- environment-variable configuration;
- optional YAML configuration;
- Dockerfile;
- package metadata and console command;
- unit, protocol, integration, and container smoke tests;
- examples for `curl` and the official-style Python client configuration.

### 6.2 Near-term scope after 0.1

The architecture should permit, but version 0.1 need not fully implement:

- JSON response modes;
- multiple choices through `n`;
- log probability placeholders;
- configurable request matching rules;
- record-and-replay fixtures;
- an optional Responses API compatibility layer;
- a small administrative scenario API;
- scenario packs loaded from directories;
- request capture for test assertions;
- deterministic multimodal placeholders;
- Prometheus metrics;
- OpenTelemetry instrumentation.

### 6.3 Explicit non-goals

Version 0.1 must not attempt to:

- run or embed a real LLM;
- produce semantically reliable answers;
- evaluate prompts;
- measure model quality;
- emulate provider-side moderation;
- reproduce proprietary tokenization exactly;
- implement every OpenAI endpoint;
- provide embeddings;
- provide image, audio, video, batch, file, fine-tuning, vector-store, or assistant APIs;
- persist conversations;
- provide tenant isolation;
- serve as a production chatbot;
- conceal that responses are synthetic;
- guarantee compatibility with every historical OpenAI API variation.

---

## 7. Compatibility Contract

### 7.1 Target API

The primary compatibility target is the OpenAI Chat Completions request and response shape exposed at:

```text
POST /v1/chat/completions
```

The implementation should follow the current public API reference closely for the supported subset. The official API reference describes Chat Completions as accepting a list of conversation messages and returning a response, with non-streaming responses represented as `chat.completion` objects and streamed responses represented as chunk events.

Cuttlefish is a compatibility implementation, not an OpenAI service. Documentation must use phrases such as “OpenAI-compatible” and “OpenAI-shaped,” not “OpenAI-certified” or any wording that implies endorsement.

### 7.2 Compatibility levels

Every request field should fall into one of four documented categories:

1. **Implemented**  
   The field affects behavior and is tested.

2. **Accepted and ignored**  
   The field is valid input but does not affect synthetic generation.

3. **Partially implemented**  
   A documented subset is honored.

4. **Rejected**  
   The field is unsupported and returns a clear API-shaped error.

A compatibility matrix must live in the repository documentation and be tested against implementation metadata where practical.

### 7.3 Initial supported request fields

Version 0.1 should support or intentionally accept:

| Field | Initial behavior |
|---|---|
| `model` | Required. Selects a registered Cuttlefish model or scenario alias. |
| `messages` | Required. Validated and passed to the response strategy. |
| `stream` | Controls JSON response versus SSE stream. Defaults to `false`. |
| `stream_options.include_usage` | Supported where practical. Emits a final usage chunk before `[DONE]`. |
| `tools` | Parsed and made available to tool-call strategies. |
| `tool_choice` | Supports `none`, `auto`, `required`, and named function selection within documented limits. |
| `temperature` | Accepted. May influence deterministic strategy selection only if explicitly configured. Default engine behavior remains deterministic. |
| `top_p` | Accepted and ignored initially. |
| `max_tokens` | Accepted as a compatibility alias where encountered. |
| `max_completion_tokens` | Applies an approximate output budget and may produce `finish_reason: length`. |
| `n` | Version 0.1 may support only `1`; reject larger values clearly or implement them consistently. |
| `stop` | Supports string or list of strings for generated text truncation. |
| `seed` | Used to derive deterministic choices. |
| `user` | Accepted and retained in logs only when request logging permits. |
| `response_format` | Initially support ordinary text and a limited deterministic JSON-object mode. |
| `presence_penalty` | Accepted and ignored. |
| `frequency_penalty` | Accepted and ignored. |
| `logit_bias` | Accepted and ignored. |
| `logprobs` | Rejected or returned as `null`; behavior must be documented. |
| `top_logprobs` | Rejected unless `logprobs` support is implemented. |
| unknown fields | Controlled by strictness configuration. Default should be lenient for forward compatibility. |

### 7.4 Message support

The initial request model should accept message roles commonly used with Chat Completions:

- `system`;
- `developer`;
- `user`;
- `assistant`;
- `tool`.

Message content should support plain strings first. The schema should be designed so text content parts can be accepted without restructuring the entire application later.

Unsupported multimodal content should produce a clear error in strict mode. Lenient mode may extract supported text parts and ignore unsupported parts while logging a warning.

Assistant messages containing prior `tool_calls` and tool messages containing `tool_call_id` should be accepted so multi-turn tool workflows can be exercised.

### 7.5 Non-streaming response shape

A normal text completion should resemble:

```json
{
  "id": "chatcmpl-cuttlefish_...",
  "object": "chat.completion",
  "created": 1785661200,
  "model": "cuttlefish/eliza",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Why do you say your deployment pipeline keeps failing?",
        "refusal": null
      },
      "logprobs": null,
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 12,
    "completion_tokens": 9,
    "total_tokens": 21
  },
  "system_fingerprint": "fp_cuttlefish"
}
```

Exact optional fields may evolve, but the required shape must remain stable and covered by golden tests.

### 7.6 Tool-call response shape

A tool-call completion should return an assistant message with `content: null` and a `tool_calls` array. Function arguments must be serialized as a JSON string, not an embedded object.

The finish reason must be `tool_calls`.

The tool-call ID must be stable for a deterministic request.

### 7.7 Streaming response shape

Streaming uses Server-Sent Events with `Content-Type: text/event-stream`.

Each event should be encoded as:

```text
data: {json}\n\n
```

The stream should end with:

```text
data: [DONE]\n\n
```

For ordinary text generation, the stream should generally include:

1. an initial chunk containing the assistant role;
2. zero or more content delta chunks;
3. a terminal chunk containing the finish reason;
4. an optional usage chunk if requested;
5. `[DONE]`.

All chunks belonging to one completion must share the same completion ID, creation timestamp, and model identifier.

Tool-call streaming must support arguments split across multiple deltas. Chunk boundaries must not be treated as semantic boundaries by the server or tests.

### 7.8 Errors

Errors should use an OpenAI-shaped envelope:

```json
{
  "error": {
    "message": "The model 'unknown' does not exist.",
    "type": "invalid_request_error",
    "param": "model",
    "code": "model_not_found"
  }
}
```

At minimum, implement consistent mappings for:

- validation errors: HTTP 400;
- authentication failures when auth simulation is enabled: HTTP 401;
- missing model: HTTP 404 or provider-compatible 400 behavior selected and documented;
- rate limits: HTTP 429;
- internal synthetic failures: HTTP 500;
- overloaded/unavailable scenarios: HTTP 503.

FastAPI or Pydantic default validation responses must not leak directly to clients. They must be normalized into the project error envelope.

---

## 8. User Experience

### 8.1 Zero-configuration startup

Running:

```bash
cuttlefish serve
```

must start the service on:

```text
0.0.0.0:8000
```

with:

- no required API key;
- default model `cuttlefish/eliza`;
- both streaming and non-streaming enabled;
- deterministic behavior;
- concise startup logging;
- health endpoints enabled.

### 8.2 Docker startup

The canonical quick start should be:

```bash
docker run --rm -p 8000:8000 ghcr.io/<owner>/cuttlefish:latest
```

The container should run as a non-root user and expose port `8000`.

### 8.3 Python package startup

Support:

```bash
pip install cuttlefish
cuttlefish serve
```

Also support ephemeral execution with modern package runners when packaging permits:

```bash
uvx cuttlefish serve
```

### 8.4 Client configuration

A typical client should require only a base URL change and a placeholder API key when the SDK insists on one:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cuttlefish",
)

response = client.chat.completions.create(
    model="cuttlefish/eliza",
    messages=[{"role": "user", "content": "My tests are nervous."}],
)

print(response.choices[0].message.content)
```

The project tests should include compatibility tests using the current official Python SDK, while keeping the server independent of that SDK at runtime.

---

## 9. Synthetic Model Registry

### 9.1 Model names as behavior selectors

Cuttlefish should expose named synthetic models. This permits standard OpenAI clients to select behavior without custom headers.

Initial built-in models:

| Model ID | Purpose |
|---|---|
| `cuttlefish/eliza` | Conversational ELIZA-style replies. Default. |
| `cuttlefish/echo` | Echoes the most recent supported user content. |
| `cuttlefish/fixed` | Returns a configured fixed message. |
| `cuttlefish/json` | Returns deterministic JSON content. |
| `cuttlefish/tool-call` | Selects and calls a supplied tool deterministically. |
| `cuttlefish/slow` | Text completion with configured latency. |
| `cuttlefish/error-400` | Returns a synthetic invalid request. |
| `cuttlefish/error-401` | Returns a synthetic authentication failure. |
| `cuttlefish/error-429` | Returns a synthetic rate-limit response. |
| `cuttlefish/error-500` | Returns a synthetic server failure. |
| `cuttlefish/error-503` | Returns a synthetic unavailable response. |
| `cuttlefish/broken-stream` | Starts a stream and terminates abnormally. |

### 9.2 Model metadata

`GET /v1/models` should list all enabled model aliases using an OpenAI-compatible list envelope.

Each model object should include at least:

- `id`;
- `object: model`;
- `created`;
- `owned_by: cuttlefish`.

Custom models loaded through configuration should appear in the registry.

### 9.3 Separation between model and scenario

Internally, a model definition should resolve to:

- a response strategy;
- strategy configuration;
- timing profile;
- fault profile;
- capability flags.

Do not scatter model-name conditionals throughout route handlers.

---

## 10. Architecture

### 10.1 High-level flow

```text
HTTP request
    ↓
ASGI application
    ↓
request parsing and compatibility validation
    ↓
model/scenario resolution
    ↓
normalized completion context
    ↓
response strategy
    ↓
canonical completion result
    ↓
post-processing
    ├── stop handling
    ├── approximate token budgeting
    ├── usage calculation
    └── fault/timing plan
    ↓
serializer
    ├── JSON chat completion
    └── SSE chat completion chunks
    ↓
HTTP response
```

### 10.2 Recommended stack

- Python 3.12 or later;
- FastAPI for routing, dependency injection, and OpenAPI visibility;
- Starlette primitives for streaming responses and disconnect handling;
- Uvicorn as the default ASGI server;
- Pydantic v2 for public request and response models;
- Typer or Click for the CLI;
- `pydantic-settings` or a small explicit configuration loader;
- PyYAML only if YAML configuration is included in the first release;
- pytest;
- pytest-asyncio or AnyIO;
- HTTPX for integration tests;
- Ruff for linting and formatting;
- mypy or Pyright for static checking.

Dependency count should remain small. A dependency must earn its tentacle.

### 10.3 Package layout

Recommended initial structure:

```text
cuttlefish/
├── pyproject.toml
├── README.md
├── LICENSE
├── CHANGELOG.md
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── src/
│   └── cuttlefish/
│       ├── __init__.py
│       ├── __main__.py
│       ├── app.py
│       ├── cli.py
│       ├── config.py
│       ├── logging.py
│       ├── ids.py
│       ├── clock.py
│       ├── api/
│       │   ├── __init__.py
│       │   ├── dependencies.py
│       │   ├── errors.py
│       │   ├── health.py
│       │   ├── models.py
│       │   └── chat_completions.py
│       ├── protocol/
│       │   ├── __init__.py
│       │   ├── requests.py
│       │   ├── responses.py
│       │   ├── messages.py
│       │   ├── tools.py
│       │   └── usage.py
│       ├── domain/
│       │   ├── __init__.py
│       │   ├── completion.py
│       │   ├── context.py
│       │   ├── scenario.py
│       │   └── registry.py
│       ├── strategies/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── eliza.py
│       │   ├── echo.py
│       │   ├── fixed.py
│       │   ├── json_response.py
│       │   ├── scripted.py
│       │   └── tool_call.py
│       ├── streaming/
│       │   ├── __init__.py
│       │   ├── chunks.py
│       │   ├── chunkers.py
│       │   ├── sse.py
│       │   └── faults.py
│       ├── scenarios/
│       │   ├── __init__.py
│       │   ├── builtins.py
│       │   ├── loader.py
│       │   └── matching.py
│       └── fixtures/
│           └── default.yaml
├── tests/
│   ├── unit/
│   ├── protocol/
│   ├── integration/
│   ├── sdk/
│   ├── container/
│   ├── fixtures/
│   └── golden/
└── examples/
    ├── curl/
    ├── python/
    ├── javascript/
    └── scenarios/
```

This is a target shape, not a demand for empty modules. Do not create files that have no immediate responsibility.

### 10.4 Dependency direction

Dependencies should point inward:

```text
api → protocol/domain → strategies/streaming
```

The domain layer must not import FastAPI.

Strategies must not build HTTP responses.

Streaming code must consume canonical completion results, not invoke strategies directly.

Configuration loading must resolve to typed domain configuration before request handling.

---

## 11. Core Domain Model

### 11.1 Completion context

Normalize incoming requests into a framework-independent context:

```python
@dataclass(frozen=True, slots=True)
class CompletionContext:
    request_id: str
    model: str
    messages: tuple[NormalizedMessage, ...]
    tools: tuple[ToolDefinition, ...]
    tool_choice: ToolChoice
    response_format: ResponseFormat
    seed: int
    max_output_tokens: int | None
    stop_sequences: tuple[str, ...]
    metadata: Mapping[str, Any]
```

The exact implementation may use Pydantic or dataclasses, but the domain object should be immutable after normalization where practical.

### 11.2 Canonical completion result

All strategies should produce one canonical result:

```python
@dataclass(frozen=True, slots=True)
class CompletionResult:
    content: str | None
    tool_calls: tuple[GeneratedToolCall, ...]
    finish_reason: FinishReason
    annotations: Mapping[str, Any]
```

Invariants:

- text responses have `content` and no tool calls;
- tool-call responses may have `content=None` and one or more tool calls;
- `finish_reason` agrees with the payload;
- strategies do not calculate HTTP usage envelopes;
- strategies do not decide SSE chunk boundaries;
- strategies do not sleep.

### 11.3 Response plan

After strategy execution, build a response plan:

```python
@dataclass(frozen=True, slots=True)
class ResponsePlan:
    completion_id: str
    created: int
    model: str
    result: CompletionResult
    usage: Usage
    timing: TimingProfile
    fault: FaultProfile | None
```

This plan is the single source for JSON and streaming serialization.

### 11.4 Strategy interface

```python
class ResponseStrategy(Protocol):
    name: str

    async def complete(self, context: CompletionContext) -> CompletionResult:
        ...
```

Strategies may be synchronous internally, but exposing an async interface keeps composition simple and permits future fixture I/O without route-layer changes.

### 11.5 Registry

A model registry should resolve model IDs to immutable scenario definitions.

```python
@dataclass(frozen=True, slots=True)
class ModelScenario:
    id: str
    strategy_name: str
    strategy_config: Mapping[str, Any]
    timing: TimingProfile
    fault: FaultProfile | None
    capabilities: CapabilitySet
```

The registry must fail fast during startup for duplicate IDs, unknown strategies, or invalid scenario configuration.

---

## 12. Response Strategies

### 12.1 ELIZA strategy

The ELIZA strategy provides conversational-looking responses without inference.

Requirements:

- deterministic for a given normalized input and seed;
- examine the most recent meaningful user text;
- support multiple turns solely through supplied message history;
- use keyword and pattern matching;
- reflect selected pronouns and phrases where safe and grammatically reasonable;
- avoid pretending to know facts;
- avoid diagnosing, counseling, or making safety claims;
- include stable fallback responses;
- remain dependency-free;
- keep rule data separate from matching logic;
- have comprehensive tests for pattern priority and transformations.

Suggested processing:

1. extract the most recent non-empty user text;
2. normalize whitespace while preserving original text for reflection;
3. detect special conversational categories;
4. evaluate ordered regex or token patterns;
5. capture a phrase where relevant;
6. apply person transformations such as `I` to `you`;
7. select a response template deterministically;
8. render and sanitize the output;
9. apply stop and length post-processing outside the strategy.

Example categories:

- greetings;
- statements containing “I am”;
- statements containing “I feel”;
- desire statements;
- causal statements using “because”;
- questions;
- family terms;
- computer or machine references;
- absolute terms such as “always” and “never”;
- fallback reflection.

Do not copy an existing ELIZA implementation wholesale without license review. Reimplement the concept with original rules and wording.

### 12.2 Echo strategy

The echo strategy returns the most recent user text.

Configurable options:

- prefix;
- suffix;
- maximum characters;
- include role label;
- empty-input fallback.

This strategy is useful for transport tests, Unicode tests, and verifying that input reaches the endpoint intact.

### 12.3 Fixed strategy

Returns a configured fixed string.

It should be the simplest deterministic fixture for smoke tests.

### 12.4 JSON strategy

Returns deterministic valid JSON encoded as assistant content.

Requirements:

- configurable object template;
- stable key order where serialization permits;
- support `response_format` compatibility;
- never produce invalid JSON unless an explicit fault scenario requests it.

### 12.5 Scripted strategy

Returns responses from a configured script.

The initial stateless implementation should match based on request characteristics rather than mutable server-side turn counters.

Possible match keys:

- exact latest user text;
- regex latest user text;
- message count;
- presence of a system prompt;
- requested model;
- tool names;
- prior tool result;
- explicit Cuttlefish scenario metadata.

A later optional stateful mode may use a session key, but it is not required for version 0.1.

### 12.6 Tool-call strategy

The tool-call strategy must generate valid deterministic tool calls from request-provided tool definitions.

Selection rules:

1. if `tool_choice` names a function, select that function or return a validation error;
2. if `tool_choice` is `none`, return text rather than a tool call;
3. if `tool_choice` is `required`, select a tool deterministically;
4. if `tool_choice` is `auto`, use configured behavior, defaulting to the first function after stable ordering;
5. if no tools are supplied, return a clear invalid-request error for a tool-call-only model.

Argument generation:

- inspect JSON Schema properties;
- generate simple deterministic values for strings, numbers, integers, booleans, arrays, objects, and enums;
- honor required properties;
- prefer the first enum value;
- use property names to choose readable placeholders where practical;
- cap recursion depth;
- reject unsupported recursive or pathological schemas cleanly;
- serialize the resulting object as a compact JSON string.

Example generated values:

| Schema | Generated value |
|---|---|
| string | `"mock-value"` |
| integer | `1` |
| number | `1.0` |
| boolean | `true` |
| enum | first declared value |
| array | one generated item unless constrained otherwise |
| object | generated required fields |

The generator is a test fixture builder, not a general JSON Schema implementation.

### 12.7 Strategy safety

Strategies must not:

- execute tools;
- access the network;
- read arbitrary files;
- evaluate code;
- interpolate secrets from environment variables;
- treat prompt content as configuration;
- deserialize arbitrary Python objects.

---

## 13. Scenario System

### 13.1 Purpose

A scenario combines content behavior, timing, protocol serialization options, and faults.

Examples:

```yaml
models:
  cuttlefish/eliza:
    strategy: eliza

  cuttlefish/slow:
    strategy: eliza
    timing:
      first_token_delay_ms: 500
      inter_chunk_delay_ms: 75

  cuttlefish/error-429:
    strategy: fixed
    response: "unused"
    fault:
      type: http_error
      status: 429
      code: rate_limit_exceeded
```

### 13.2 Selection mechanisms

Primary selection must use the `model` field.

Optionally support a disabled-by-default request header for test harnesses:

```text
X-Cuttlefish-Scenario: <scenario-id>
```

This override must be configurable because production-like client tests may need to ensure only standard fields are used.

Do not depend on arbitrary extra JSON fields for core behavior. Many SDKs strip or constrain them.

### 13.3 Configuration precedence

Recommended precedence, highest first:

1. CLI arguments;
2. environment variables;
3. explicit configuration file;
4. built-in defaults.

Scenario definitions from a configuration file should extend or override built-in model aliases according to a documented rule. Duplicate IDs should not be silently ambiguous.

### 13.4 Strictness modes

Support:

- `lenient`: accept known-compatible extra fields and ignore unsupported optional fields;
- `strict`: reject unsupported fields and unsupported content types;
- `diagnostic`: behave leniently but include warnings in logs and optional response headers.

Default to `lenient` for practical SDK compatibility.

---

## 14. Streaming

### 14.1 Streaming goals

Streaming is a first-class feature, not an afterthought. The implementation must exercise real client streaming paths.

### 14.2 Chunking strategies

Provide deterministic chunkers:

- `whole`: one content delta;
- `word`: chunks around words while preserving exact reconstruction;
- `character`: one Unicode code point per chunk;
- `fixed`: chunks by configurable character count;
- `pattern`: configured chunk lengths;
- `tool-arguments`: deliberately split JSON arguments across chunks.

Default to a modest word-like chunker that feels realistic without claiming token equivalence.

Chunking must preserve the exact generated content when concatenated.

### 14.3 Unicode correctness

Normal streams must never split encoded UTF-8 bytes incorrectly. Python strings should be chunked before encoding.

A dedicated malformed-stream fault may intentionally emit invalid bytes, but this must bypass the normal chunker and be clearly isolated.

### 14.4 Timing

Timing profile fields:

- request delay;
- first-token delay;
- inter-chunk delay;
- final-chunk delay;
- optional deterministic jitter;
- maximum total duration.

All delays should be async and cancellation-aware.

Tests must use injected clocks or tiny durations. The unit suite must not become a meditation retreat.

### 14.5 Disconnect handling

The generator should detect client disconnect or cancellation and stop generation promptly.

No background task should continue sleeping or producing chunks after the client is gone.

### 14.6 Streaming headers

Set at least:

- `Content-Type: text/event-stream; charset=utf-8`;
- `Cache-Control: no-cache`;
- a proxy-buffering prevention header where appropriate, such as `X-Accel-Buffering: no`.

Do not set a fixed content length.

### 14.7 Stream usage

When `stream_options.include_usage` is true, emit usage information in the provider-compatible final portion of the stream. Lock expected behavior in golden tests.

---

## 15. Fault Injection

### 15.1 Philosophy

Fault injection is a core feature. It must be explicit, deterministic, safe, and testable.

### 15.2 HTTP-level faults

Implement scenarios for:

- 400 invalid request;
- 401 authentication error;
- 403 permission error;
- 404 model not found;
- 408 timeout-like response;
- 409 conflict if useful;
- 429 rate limit;
- 500 internal error;
- 502 bad gateway;
- 503 unavailable;
- 504 gateway timeout.

Each should permit configuration of:

- status;
- error type;
- error code;
- message;
- `Retry-After` header;
- pre-response delay.

### 15.3 Stream faults

Implement selected stream faults:

- disconnect before first event;
- disconnect after role event;
- disconnect after N content chunks;
- omit `[DONE]`;
- invalid JSON event;
- truncated JSON event;
- duplicate terminal chunk;
- content after finish reason;
- stalled stream after N chunks;
- malformed SSE field;
- invalid UTF-8 bytes in an explicitly unsafe test mode;
- tool-call arguments cut off midway;
- mismatched completion ID in one chunk.

Not all faults need built-in model aliases, but they should be expressible by configuration and covered by focused tests.

### 15.4 Safety controls

Pathological scenarios such as an indefinitely stalled stream must have a server-side maximum duration unless the operator explicitly disables it.

The default distribution must not expose arbitrary memory amplification or unbounded output controls.

---

## 16. Usage and Token Approximation

### 16.1 Goal

Usage metadata exists to exercise client accounting paths. It does not need to match OpenAI tokenization exactly.

### 16.2 Default estimator

Use a deterministic lightweight estimator. A reasonable initial approximation is based on Unicode-aware text length and message overhead.

For example:

```text
estimated_tokens = max(1, ceil(character_count / 4))
```

Add documented fixed overhead per message and tool definition if useful.

### 16.3 Pluggable interface

```python
class TokenEstimator(Protocol):
    def estimate_prompt(self, context: CompletionContext) -> int: ...
    def estimate_completion(self, result: CompletionResult) -> int: ...
```

A future optional tokenizer integration must not become a required dependency.

### 16.4 Length limits

When `max_completion_tokens` is supplied:

- estimate or enforce an approximate text budget;
- truncate at a valid string boundary;
- use `finish_reason: length`;
- ensure streamed and non-streamed content agree;
- do not truncate tool-call JSON into invalid output unless the selected scenario is explicitly testing malformed tool calls.

---

## 17. Determinism

### 17.1 Seed derivation

If the request supplies `seed`, use it.

Otherwise derive a stable seed from:

- normalized model ID;
- normalized messages;
- normalized tool definitions;
- server default seed.

Use a stable hash algorithm whose output is not affected by Python hash randomization.

### 17.2 IDs and timestamps

Production-like mode may use real timestamps and random-looking IDs.

Tests require injectable ID and clock providers.

Support a deterministic test mode in which IDs and timestamps derive from the request seed or fixed providers.

### 17.3 Canonicalization

Stable hashing must use canonical JSON serialization:

- UTF-8;
- sorted object keys;
- consistent separators;
- explicit handling of omitted versus null values.

### 17.4 Concurrency

Determinism must not depend on global mutable random state. Each request gets an isolated random generator created from its effective seed.

---

## 18. Configuration

### 18.1 Environment variables

Use a clear prefix:

```text
CUTTLEFISH_HOST
CUTTLEFISH_PORT
CUTTLEFISH_LOG_LEVEL
CUTTLEFISH_DEFAULT_MODEL
CUTTLEFISH_DEFAULT_SEED
CUTTLEFISH_STRICTNESS
CUTTLEFISH_CONFIG
CUTTLEFISH_REQUIRE_API_KEY
CUTTLEFISH_API_KEYS
CUTTLEFISH_FIRST_TOKEN_DELAY_MS
CUTTLEFISH_INTER_CHUNK_DELAY_MS
CUTTLEFISH_MAX_OUTPUT_CHARACTERS
CUTTLEFISH_MAX_REQUEST_BYTES
CUTTLEFISH_ENABLE_DOCS
```

### 18.2 CLI

Recommended commands:

```text
cuttlefish serve
cuttlefish models
cuttlefish validate-config <path>
cuttlefish version
```

Recommended `serve` options:

```text
--host
--port
--config
--default-model
--seed
--strictness
--log-level
--require-api-key
--reload
```

`--reload` is for local development only and should not be the container default.

### 18.3 Configuration validation

Configuration errors must fail startup with concise, actionable messages. Do not start partially with silently skipped scenarios.

### 18.4 Secrets

Cuttlefish does not need real provider keys.

Optional authentication simulation should compare incoming bearer tokens against configured test values. Logs must redact authorization headers.

---

## 19. Observability

### 19.1 Logging

Default logs should be concise and structured enough for containers.

Each request log should include, subject to privacy configuration:

- Cuttlefish request ID;
- HTTP method and route;
- selected model/scenario;
- streaming flag;
- status;
- duration;
- finish reason;
- prompt and completion size estimates;
- fault name if any.

Do not log message content by default.

### 19.2 Headers

Add useful diagnostic headers:

```text
X-Cuttlefish-Request-Id
X-Cuttlefish-Model
X-Cuttlefish-Scenario
```

Diagnostic headers should be stable and documented. Avoid cluttering compatibility responses with unnecessary custom fields.

### 19.3 Health endpoints

`GET /health` indicates the process is alive.

`GET /ready` indicates configuration and scenario registry initialization succeeded.

Responses should be tiny and stable:

```json
{"status":"ok"}
```

### 19.4 Metrics

Metrics are not required for version 0.1. Keep request lifecycle hooks clean enough to add them later.

---

## 20. Security and Operational Boundaries

Even a fake brain can make a real mess if it accepts unbounded input.

Implement:

- configurable maximum request body size;
- configurable maximum message count;
- configurable maximum cumulative text size;
- configurable maximum tool count;
- configurable maximum tool-schema depth;
- configurable maximum generated output size;
- bounded regex behavior;
- safe YAML loading;
- no arbitrary imports from configuration;
- no dynamic Python evaluation;
- no prompt-controlled filesystem access;
- no outbound network calls;
- authorization header redaction;
- non-root container execution;
- dependency pinning or lockfile strategy;
- routine vulnerability scanning in CI.

CORS should be disabled or restrictive by default. Provide explicit configuration for browser-based local development.

The service is intended for development and test environments. Documentation must warn users not to expose unrestricted fault-injection or diagnostic instances publicly.

---

## 21. Container Design

### 21.1 Goals

The image should be:

- simple;
- reproducible;
- architecture-neutral where dependencies permit;
- non-root;
- free of compilers and build tools in the runtime layer;
- health-checkable;
- modest in size;
- usable on amd64 and arm64.

### 21.2 Dockerfile

Use a multi-stage build if it meaningfully reduces size or improves reproducibility. Otherwise prefer a straightforward, auditable image.

Conceptual shape:

```dockerfile
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN groupadd --system cuttlefish \
    && useradd --system --gid cuttlefish --create-home cuttlefish

WORKDIR /app

COPY dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl \
    && rm -f /tmp/*.whl

USER cuttlefish
EXPOSE 8000

HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

ENTRYPOINT ["cuttlefish"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8000"]
```

The final implementation may use a builder stage to produce the wheel.

### 21.3 Image publication

Publish versioned tags:

```text
latest
0
0.1
0.1.0
sha-<commit>
```

Do not overwrite immutable semantic-version tags.

### 21.4 Compose example

Provide a minimal `docker-compose.yml` showing another service pointing its OpenAI base URL to Cuttlefish.

---

## 22. Packaging and Distribution

### 22.1 Python packaging

Use a modern `pyproject.toml` and a `src` layout.

Expose:

```toml
[project.scripts]
cuttlefish = "cuttlefish.cli:app"
```

### 22.2 Versioning

Use semantic versioning.

Protocol behavior changes that can break tests or clients must be treated as compatibility changes and documented clearly.

### 22.3 License

Choose a permissive open-source license suitable for broad infrastructure adoption, such as Apache-2.0 or MIT. The project owner should make the final choice before publication.

Apache-2.0 offers an explicit patent grant. MIT is shorter. Do not mix copied ELIZA rule text or third-party fixtures without license review.

---

## 23. Testing Strategy

### 23.1 Test philosophy

Cuttlefish is itself test infrastructure. Its own tests must therefore be unusually disciplined.

Tests should verify protocol bytes and behavior, not only Python objects.

### 23.2 Unit tests

Cover:

- message normalization;
- stable seed derivation;
- ID generation;
- ELIZA pattern priority;
- ELIZA reflection transformations;
- echo and fixed strategies;
- JSON generation;
- tool selection;
- JSON Schema fixture generation;
- stop sequences;
- approximate length limiting;
- token estimation;
- chunk reconstruction;
- scenario validation;
- configuration precedence;
- error normalization.

### 23.3 Protocol golden tests

Store canonical JSON and SSE outputs as golden fixtures.

Golden tests should cover:

- normal text completion;
- empty input fallback;
- length finish;
- tool call;
- streamed text;
- streamed tool arguments;
- usage-in-stream;
- model listing;
- each standard error envelope;
- selected malformed streams.

Normalize intentionally variable fields through injected clocks and IDs rather than brittle regex replacement.

### 23.4 ASGI integration tests

Use HTTPX against the ASGI app for fast tests.

Verify:

- HTTP status;
- content type;
- headers;
- request limits;
- streaming event boundaries;
- disconnect cancellation;
- error handlers;
- health and readiness.

### 23.5 Real socket tests

At least a small test set must launch Uvicorn on a real local socket. ASGI in-process tests can hide buffering and transport differences.

Verify:

- SSE arrives incrementally;
- proxy-relevant headers;
- cancellation;
- startup and shutdown;
- CLI arguments.

### 23.6 SDK compatibility tests

Test the server against supported versions of common clients, initially:

- the official OpenAI Python SDK;
- direct `curl`;
- optionally the official JavaScript/TypeScript SDK.

SDKs are development/test dependencies, not runtime dependencies.

Test:

- base URL configuration;
- non-streaming response parsing;
- streaming iteration;
- tool-call parsing;
- model listing;
- error object parsing.

### 23.7 Container smoke tests

CI must:

1. build the image;
2. run it;
3. wait for readiness;
4. send non-streaming request;
5. send streaming request;
6. verify model listing;
7. verify a fault scenario;
8. stop the container cleanly.

### 23.8 Property tests

Property-based testing is useful but optional for version 0.1. High-value candidates:

- chunk concatenation always reconstructs content;
- generated tool arguments are valid JSON;
- deterministic input yields deterministic output;
- error serialization never leaks framework-native validation shapes.

### 23.9 Performance tests

Cuttlefish is not performance-sensitive, but it should not accidentally serialize all streams globally.

Add a modest concurrency smoke benchmark, for example 100 concurrent short requests, to catch locks, blocking sleeps, and obvious leaks. Do not advertise benchmark numbers as a production capacity guarantee.

---

## 24. Quality Gates

The main branch should require:

- unit and integration tests passing;
- formatting check;
- linting check;
- static type check;
- package build;
- container build;
- container smoke test;
- dependency vulnerability scan;
- no uncommitted generated files;
- documentation examples tested where practical.

Recommended tooling:

```text
ruff check
ruff format --check
mypy src
pytest
python -m build
```

Choose one static checker and configure it seriously rather than installing several decorative judges.

Target high coverage for protocol, strategy, and streaming code. Coverage percentage is a signal, not a deity. Critical branch behavior matters more than a vanity number.

---

## 25. Documentation Requirements

The repository must include:

### 25.1 README

The README should contain:

- one-sentence purpose;
- quick-start Docker command;
- quick-start Python command;
- `curl` example;
- Python client example;
- streaming example;
- tool-call example;
- built-in model table;
- configuration summary;
- warning that Cuttlefish does not run an LLM;
- link to compatibility matrix;
- link to scenario documentation;
- license.

### 25.2 Compatibility matrix

Document each relevant request and response field as implemented, ignored, partial, or unsupported.

### 25.3 Scenario guide

Document built-in scenarios and custom YAML syntax with complete examples.

### 25.4 Testing guide

Show how downstream projects can use Cuttlefish in:

- local development;
- Docker Compose;
- GitHub Actions;
- pytest fixtures;
- integration tests in other languages.

### 25.5 Architecture document

Preserve the core principles and dependency boundaries from this implementation plan in `docs/architecture.md`.

### 25.6 Limitations

Be explicit that:

- token counts are approximate;
- content is synthetic;
- semantic behavior does not represent real models;
- only a subset of the API is supported;
- compatibility may track evolving public API behavior over time.

---

## 26. Implementation Phases

The project is suitable for a strong coding agent to implement in one coordinated pass, but the work should still be committed in coherent phases.

### Phase 0: Repository foundation

Deliver:

- `pyproject.toml`;
- source layout;
- CLI skeleton;
- app factory;
- health endpoints;
- lint, format, type, and test configuration;
- initial CI;
- Dockerfile skeleton;
- README quick-start skeleton.

Acceptance:

- package installs;
- `cuttlefish version` works;
- `cuttlefish serve` starts;
- health endpoint returns 200;
- CI is green.

### Phase 1: Protocol models and non-streaming completion

Deliver:

- request models;
- normalized message model;
- response envelope models;
- error normalization;
- model registry;
- fixed and echo strategies;
- non-streaming `/v1/chat/completions`;
- `/v1/models` and `/v1/models/{id}`;
- deterministic clock and ID abstractions;
- token estimation.

Acceptance:

- official-style client parses the response;
- unknown model produces normalized error;
- golden tests cover completion and model list;
- no framework-native validation response leaks.

### Phase 2: ELIZA

Deliver:

- rule data;
- ordered matcher;
- phrase reflection;
- deterministic template choice;
- fallback behavior;
- multi-turn tests using supplied history;
- documentation identifying ELIZA as synthetic conversational behavior.

Acceptance:

- common inputs produce coherent replies;
- same input and seed produce same reply;
- empty and unusual Unicode input do not crash;
- no server-side session is required.

### Phase 3: Streaming

Deliver:

- canonical response plan;
- chunk data models;
- content chunkers;
- SSE encoder;
- streamed route behavior;
- timing profiles;
- disconnect handling;
- stream usage support;
- real-socket incremental delivery tests.

Acceptance:

- streamed content reconstructs non-streaming content exactly;
- SDK streaming works;
- `[DONE]` appears exactly once in normal streams;
- client disconnect cancels generation promptly.

### Phase 4: Tool calls and JSON mode

Deliver:

- tool definition models;
- tool-choice normalization;
- deterministic tool selection;
- limited JSON Schema argument generation;
- tool-call response and stream serialization;
- deterministic JSON response strategy;
- examples.

Acceptance:

- SDK parses tool calls;
- arguments are valid JSON strings;
- required named tool selection works;
- streamed argument fragments reconstruct exactly;
- invalid tool choice returns a normalized error.

### Phase 5: Scenarios and faults

Deliver:

- scenario model;
- built-in scenario registry;
- YAML loader;
- configuration validation;
- timing scenarios;
- HTTP errors;
- selected broken-stream behaviors;
- model aliases for common faults.

Acceptance:

- each built-in fault has a deterministic test;
- invalid configuration fails startup;
- dangerous indefinite faults are bounded by default;
- normal paths remain unaffected.

### Phase 6: Distribution hardening

Deliver:

- finalized multi-architecture-friendly container;
- non-root runtime;
- complete README;
- compatibility matrix;
- compose example;
- GitHub Actions examples;
- package build and publication workflows;
- container publication workflow;
- changelog;
- security notes;
- license.

Acceptance:

- fresh user can run Docker command and receive a completion;
- package installs into a clean environment;
- container smoke suite passes;
- documentation examples are validated.

---

## 27. Version 0.1 Acceptance Criteria

Version 0.1 is complete when all of the following are true:

1. A user can start Cuttlefish using one Docker command.
2. `GET /health` and `GET /ready` return successful JSON responses.
3. `GET /v1/models` lists built-in synthetic models.
4. An OpenAI-compatible client can request a non-streaming chat completion.
5. The same client can consume an SSE streaming completion incrementally.
6. Streamed text reconstructs the equivalent non-streamed content.
7. The ELIZA strategy provides deterministic conversational replies.
8. Echo and fixed strategies work.
9. A supplied function tool can be returned as a valid deterministic tool call.
10. Tool-call arguments are valid JSON strings.
11. Approximate usage is included in normal completions.
12. Requested stream usage is emitted in the documented form.
13. `max_completion_tokens` can produce a `length` finish reason.
14. Stop sequences truncate generated text consistently.
15. Standard validation errors use an OpenAI-shaped error envelope.
16. Built-in 401, 429, 500, and 503 scenarios work.
17. At least one interrupted-stream scenario works.
18. Timing can be configured without blocking the event loop.
19. Client disconnect stops stream work.
20. Configuration can be provided through environment variables and YAML.
21. The container runs as non-root.
22. Unit, protocol, SDK, real-socket, and container smoke tests pass.
23. Runtime has no model, GPU, database, or external-service dependency.
24. The README can take a new developer from zero to first response without undocumented steps.
25. The compatibility matrix accurately describes implementation behavior.

---

## 28. Coding-Agent Instructions

The initial implementation is expected to be produced largely by a coding agent. The following rules are mandatory.

### 28.1 Work from the contract inward

Implement domain models and golden protocol examples before decorating the CLI or adding optional abstractions.

### 28.2 Do not invent scope silently

When a request field is not fully supported, classify it explicitly as accepted-and-ignored, partially implemented, or rejected. Add it to the compatibility matrix and tests.

### 28.3 Do not substitute a real LLM

No external model API, local model package, transformer dependency, or network fallback is permitted.

### 28.4 Do not fork streaming logic

Generate one canonical completion result, then serialize it as JSON or SSE. Tool-call data must follow the same rule.

### 28.5 Avoid global mutable state

No global random generator, mutable scenario counters, or shared request context. Registries may be immutable after startup.

### 28.6 Preserve deterministic behavior

Do not use Python's process-randomized `hash()` for stable behavior. Use an explicit cryptographic or stable digest.

### 28.7 Normalize all public errors

No Pydantic validation array, raw exception, traceback, or Starlette error page may reach an API client in normal configuration.

### 28.8 Keep I/O cancellation-aware

Use async sleeps and stop stream production on cancellation or disconnect.

### 28.9 Test bytes, not intentions

For protocol behavior, assert serialized JSON, SSE lines, headers, and event order.

### 28.10 Keep functions and modules narrow

Prefer readable, explicit code and short dependency paths. Do not create a generic plugin bus, service container, event system, or dependency-injection framework unless the existing requirements demonstrably need one.

### 28.11 Explain deviations

If implementation must deviate from this document because of an API or framework constraint, record the decision in an architecture decision record under `docs/decisions/`.

### 28.12 Finish the whole vertical slice

A feature is not complete until it includes:

- implementation;
- validation;
- unit tests;
- protocol or integration tests;
- documentation;
- compatibility-matrix update;
- container compatibility where relevant.

---

## 29. Suggested Initial Configuration Example

```yaml
server:
  host: 0.0.0.0
  port: 8000
  strictness: lenient
  default_model: cuttlefish/eliza
  default_seed: 1
  max_request_bytes: 1048576
  max_output_characters: 65536

logging:
  level: INFO
  include_message_content: false

streaming:
  chunker: word
  first_token_delay_ms: 0
  inter_chunk_delay_ms: 0
  maximum_duration_ms: 30000

models:
  cuttlefish/eliza:
    strategy: eliza

  cuttlefish/echo:
    strategy: echo
    config:
      prefix: ""
      suffix: ""

  cuttlefish/fixed:
    strategy: fixed
    config:
      content: "This is a deterministic Cuttlefish response."

  cuttlefish/slow:
    strategy: eliza
    timing:
      first_token_delay_ms: 500
      inter_chunk_delay_ms: 50

  cuttlefish/error-429:
    strategy: fixed
    config:
      content: "unused"
    fault:
      type: http_error
      status: 429
      error_type: rate_limit_error
      code: rate_limit_exceeded
      message: Synthetic Cuttlefish rate limit.
      headers:
        Retry-After: "1"
```

---

## 30. Representative Protocol Examples

### 30.1 Non-streaming request

```bash
curl http://localhost:8000/v1/chat/completions \
  -H 'Authorization: Bearer cuttlefish' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "cuttlefish/eliza",
    "messages": [
      {"role": "system", "content": "You are a test endpoint."},
      {"role": "user", "content": "My deployment pipeline keeps failing."}
    ]
  }'
```

### 30.2 Streaming request

```bash
curl -N http://localhost:8000/v1/chat/completions \
  -H 'Authorization: Bearer cuttlefish' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "cuttlefish/eliza",
    "stream": true,
    "messages": [
      {"role": "user", "content": "My stream parser is afraid."}
    ]
  }'
```

### 30.3 Tool call request

```bash
curl http://localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "cuttlefish/tool-call",
    "messages": [
      {"role": "user", "content": "What is the weather?"}
    ],
    "tools": [
      {
        "type": "function",
        "function": {
          "name": "get_weather",
          "description": "Get weather for a city",
          "parameters": {
            "type": "object",
            "properties": {
              "city": {"type": "string"},
              "units": {
                "type": "string",
                "enum": ["metric", "imperial"]
              }
            },
            "required": ["city"]
          }
        }
      }
    ],
    "tool_choice": "required"
  }'
```

### 30.4 Rate-limit test

```bash
curl -i http://localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "cuttlefish/error-429",
    "messages": [{"role": "user", "content": "Please fail."}]
  }'
```

---

## 31. Future Evolution

The following are plausible future directions, not commitments for version 0.1.

### 31.1 Responses API

OpenAI's newer Responses API may become a valuable secondary compatibility target. It should be implemented as another protocol adapter over the same domain strategies and response planning, not as a second independent engine.

### 31.2 Record and replay

A proxy mode could record sanitized real-provider responses and replay them deterministically. This introduces privacy, secret-handling, and licensing concerns and should be designed separately.

### 31.3 Assertion endpoint

An optional test-harness API could expose captured request metadata so integration tests can assert what the application sent. This should be isolated from the compatibility API and disabled by default.

### 31.4 Stateful scripts

Optional stateful scenarios could support deterministic multi-step workflows keyed by a caller-provided session ID. They must not alter the stateless default.

### 31.5 Additional provider dialects

Adapters for other provider APIs could reuse the same strategy and scenario core. Avoid contaminating OpenAI compatibility code with provider conditionals.

### 31.6 Network condition simulation

A later transport layer could simulate bandwidth limits, header delays, and connection resets more precisely. Some of this may be better delegated to dedicated network proxies.

---

## 32. Definition of Done

Cuttlefish is successful when a developer can replace a real LLM endpoint with it, run ordinary integration flows, stream text, receive deterministic tool calls, provoke failures on command, and then restore the real endpoint without redesigning the client.

The service should feel almost disappointingly easy to run.

Its implementation should feel almost suspiciously easy to understand.

Its fake intelligence may be shallow. Its protocol behavior must not be.

---

## 33. Reference Baseline

Implementation should be checked against the current official OpenAI API documentation during development, especially:

- Chat Completions resource and create operation: <https://developers.openai.com/api/reference/resources/chat>
- Models list operation: <https://developers.openai.com/api/reference/resources/models/methods/list>
- OpenAI API reference overview: <https://developers.openai.com/api/reference/overview>

Because the external API evolves, compatibility changes should be deliberate, versioned, tested, and reflected in the compatibility matrix rather than copied automatically.

---

## 34. Final Instruction to the Implementing Agent

Build Cuttlefish as a compact piece of real infrastructure, not as a demo script.

Prioritize in this order:

1. protocol correctness for the supported subset;
2. deterministic behavior;
3. streaming correctness;
4. failure-path coverage;
5. simplicity of deployment;
6. clarity of extension;
7. playful presentation.

Do not enlarge the project merely because more abstraction is possible. Complete the specified vertical slices, test them through real client boundaries, document limitations honestly, and leave the repository in a state where another engineer can understand the entire runtime without spelunking through an aquarium of indirection.
