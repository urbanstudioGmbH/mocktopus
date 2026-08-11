# Architecture

Cuttlefish simulates an API contract, not model intelligence. Each request follows one path:

```text
HTTP JSON -> validation -> immutable context -> scenario strategy
          -> canonical CompletionResult -> post-processing + usage
          -> ResponsePlan -> JSON response or SSE chunks
```

The `CompletionResult` and `ResponsePlan` are the important boundaries. Strategies never build HTTP
responses, choose stream chunks, calculate usage, or sleep. Streaming never calls a strategy. This
keeps streamed and non-streamed content equivalent and makes timing and faults transport concerns.

The registry maps public model IDs to immutable strategy, configuration, timing, and fault data.
Routes do not contain model-name conditionals. YAML is loaded safely and validated at startup.

Stable seeds use canonical JSON plus SHA-256; no behavior depends on Python's randomized `hash()` or
a process-global random generator. Production mode uses current timestamps and random-looking IDs.
Deterministic mode derives these values from request content for golden tests.

Dependencies flow from the FastAPI adapter toward protocol/domain code and explicit strategies. The
domain module does not import FastAPI. There is no database, model runtime, network client, plugin
system, mutable conversation state, or background generation task.
