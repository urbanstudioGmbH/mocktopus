# Mocktopus - Eight tentacles. Zero parameters.

![Mocktopus, A tiny fake LLM with a suspicious number of arms.](/mocktopus.png)

Mocktopus is a standalone, OpenAI-compatible mock LLM service for integration tests. Point an OpenAI client at it and get deterministic chat completions, streaming responses, tool calls, delays, and failures—without model downloads, network calls, API keys, or usage charges.

It is designed to be small enough to run beside a test suite and expressive enough to exercise the awkward edges of an LLM integration.

> [!NOTE]
> Mocktopus 1.0 provides a stable initial public contract. Compatibility-breaking changes follow semantic versioning.

## Features

- OpenAI-compatible `POST /v1/chat/completions`
- Non-streaming and Server-Sent Events (SSE) streaming responses
- ELIZA-style replies for realistic conversational smoke tests
- Echo responses for transparent request debugging
- Scripted, deterministic fixture scenarios
- Mock tool calls with configurable names and arguments
- Fixed or jittered latency simulation
- Fault injection for HTTP errors, disconnects, malformed payloads, and truncated streams
- Reproducible behavior through explicit scenarios and random seeds
- No database, model weights, GPU, or external service dependencies
- Tiny Python process and Docker image

## Quick start

Mocktopus listens on port `8000` by default and does not require authentication. SDKs that insist
on an API key may use any non-empty placeholder. When bearer authentication is configured, clients
must instead send the exact configured token.

### Docker

Build and run the image from the repository:

```bash
docker build -t mocktopus .
docker run --rm -p 8000:8000 mocktopus
```

Then configure your client with:

```text
Base URL: http://localhost:8000/v1
API key:  mocktopus
```

### uvx

Run Mocktopus in an isolated environment without installing it into your project:

```bash
uvx mocktopus serve
```

To load scripted scenarios from YAML:

```bash
uvx mocktopus serve --config ./mocktopus.yaml
```

### Python

Install and start the service:

```bash
python -m pip install mocktopus
python -m mocktopus serve
```

Or launch it through its console command:

```bash
mocktopus serve --host 0.0.0.0 --port 8000
```

## Try it with curl

### Non-streaming chat completion

```bash
curl http://localhost:8000/v1/chat/completions \
  -H 'Authorization: Bearer mocktopus' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "mocktopus/eliza",
    "messages": [
      {"role": "user", "content": "I keep testing production by accident."}
    ]
  }'
```

The response uses the familiar OpenAI chat-completion shape:

```json
{
  "id": "chatcmpl-mocktopus-001",
  "object": "chat.completion",
  "created": 1767225600,
  "model": "mocktopus/eliza",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Why do you think you keep testing production by accident?"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 9,
    "completion_tokens": 11,
    "total_tokens": 20
  }
}
```

### Streaming chat completion

Pass `"stream": true` and disable curl's output buffering:

```bash
curl -N http://localhost:8000/v1/chat/completions \
  -H 'Authorization: Bearer mocktopus' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "mocktopus/echo",
    "stream": true,
    "messages": [
      {"role": "user", "content": "Release the chunks."}
    ]
  }'
```

Mocktopus emits OpenAI-style `chat.completion.chunk` events followed by:

```text
data: [DONE]
```

## Models and scenarios

The `model` field doubles as a compact scenario selector. This lets most test suites switch behavior without custom headers or a separate control API.

| Model | Behavior | Good for |
| --- | --- | --- |
| `mocktopus/eliza` | Reflective, ELIZA-style conversation | UI demos and conversational smoke tests |
| `mocktopus/eliza-german` | Reflective conversation in German | German-language smoke tests |
| `mocktopus/eliza-french` | Reflective conversation in French | French-language smoke tests |
| `mocktopus/echo` | Echoes the latest user input | Request plumbing and escaping checks |
| `mocktopus/fixed` | Returns one fixed response | Basic smoke tests |
| `mocktopus/json` | Returns deterministic JSON content | JSON response handling |
| `mocktopus/tool-call` | Returns a deterministic call to a supplied function | Tool routing and argument handling |
| `mocktopus/eliza-slow` | Delayed English ELIZA response | Loading states, deadlines, and cancellation |
| `mocktopus/eliza-slow-german` | Delayed German ELIZA response | Localized streaming and loading states |
| `mocktopus/eliza-slow-french` | Delayed French ELIZA response | Localized streaming and loading states |
| `mocktopus/error-<status>` | Triggers a named HTTP failure | Retry, fallback, and error-message tests |
| `mocktopus/broken-stream` | Ends a stream without `[DONE]` | Interrupted-stream handling |

Examples:

```text
mocktopus/fixed
mocktopus/tool-call
mocktopus/eliza-slow
mocktopus/error-429
```

Named fixtures are preferable for committed test suites because they keep intent readable and behavior stable. Inline model selectors are convenient for one-off tests and local debugging.

### Scripted fixtures

Define a scripted model in a YAML configuration file:

```text
mocktopus.yaml
```

```yaml
models:
  mocktopus/customer-refund:
    strategy: scripted
    config:
      steps:
        - exact: "Refund order ORD-123"
          reply: "The refund has been queued."
      fallback: "No scripted response matched."
```

```json
{
  "model": "mocktopus/customer-refund",
  "messages": [{"role": "user", "content": "Refund order ORD-123"}]
}
```

Start it with `mocktopus serve --config ./mocktopus.yaml`. Scripts match request content without mutable server-side counters, so tests do not share conversation state. See the [scenario guide](docs/scenarios.md) for timing, fault, and strategy syntax.

## Configuration

Command-line flags take precedence over environment variables, which take precedence over built-in defaults.

| Environment variable | CLI flag | Default | Purpose |
| --- | --- | --- | --- |
| `MOCKTOPUS_HOST` | `--host` | `0.0.0.0` | Address to bind |
| `MOCKTOPUS_PORT` | `--port` | `8000` | Port to listen on |
| `MOCKTOPUS_DEFAULT_MODEL` | `--default-model` | `mocktopus/eliza` | Default configured scenario (requests still name a model) |
| `MOCKTOPUS_DEFAULT_SEED` | `--seed` | `0` | Default seed for deterministic strategy choices |
| `MOCKTOPUS_STRICTNESS` | `--strictness` | `lenient` | Unknown-field handling: `lenient`, `strict`, or `diagnostic` |
| `MOCKTOPUS_CONFIG` | `--config` | — | YAML configuration file |
| `MOCKTOPUS_BEARER_TOKEN` | `--bearer-token` | — | Require an exact bearer token for every `/v1` request |
| `MOCKTOPUS_FIRST_TOKEN_DELAY_MS` | — | `0` | Delay before the first SSE event |
| `MOCKTOPUS_INTER_CHUNK_DELAY_MS` | — | `0` | Delay between SSE events |
| `MOCKTOPUS_REQUIRE_API_KEY` | `--require-api-key` | `false` | Enable bearer-token simulation |
| `MOCKTOPUS_API_KEYS` | — | — | Comma-separated accepted test keys |
| `MOCKTOPUS_MAX_REQUEST_BYTES` | — | `1048576` | Maximum request-body size |
| `MOCKTOPUS_LOG_LEVEL` | `--log-level` | `info` | Application log level |

For deterministic CI runs, prefer named fault scenarios and set an explicit request seed when a strategy offers multiple deterministic variants.

Run the following for the complete, version-specific option list:

```bash
mocktopus serve --help
```

### Bearer authentication

Provide a token when starting the server to require bearer authentication across the entire `/v1`
API, independent of the selected model:

```bash
mocktopus serve --bearer-token octopus-secret
```

For containers and shared shells, prefer the environment variable so the token is not exposed in
the process argument list:

```bash
docker run --rm -p 8000:8000 \
  -e MOCKTOPUS_BEARER_TOKEN=octopus-secret \
  mocktopus
```

Clients must then send `Authorization: Bearer octopus-secret`. `/health` and `/ready` remain
unauthenticated so container orchestrators can probe the service.

The same option can be placed in YAML as `server.bearer_token`.

## Using an OpenAI client

Any client that allows a custom base URL should be able to talk to Mocktopus. For example:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="mocktopus",
)

response = client.chat.completions.create(
    model="mocktopus/customer-refund",
    messages=[{"role": "user", "content": "Refund order ORD-123"}],
)

print(response.choices[0].message.content)
```

Mocktopus aims for wire compatibility with the supported OpenAI endpoints, not behavioral equivalence to any real model.

## Intended uses

Mocktopus is built for:

- Integration, acceptance, and end-to-end tests
- Testing streaming parsers and incremental interfaces
- Exercising tool-call orchestration without invoking real tools or models
- Reproducing rate limits, timeouts, bad payloads, and broken connections
- Developing offline or in restricted CI environments
- Fast local demos where the model itself is not the subject of the demo

## Non-goals

Mocktopus is deliberately not:

- A language model, model emulator, or quality benchmark
- A substitute for testing against the real provider before release
- A complete implementation of every OpenAI endpoint and option
- A prompt-evaluation or safety-evaluation framework
- A stateful virtual user or load-testing platform
- A production inference service

The useful promise is narrower: predictable protocol behavior, including predictably unpleasant behavior when a test asks for it.

## Development

The project uses [uv](https://docs.astral.sh/uv/) for local environments and dependency management.

```bash
git clone https://github.com/<owner>/mocktopus.git
cd mocktopus
uv sync --all-extras --dev
```

Start the development server:

```bash
uv run mocktopus serve --reload
```

Run the test suite:

```bash
uv run pytest
```

Run formatting, linting, and type checks:

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src
```

Build the package and container image:

```bash
uv build
docker build -t mocktopus .
```

The full protocol classification is in the [compatibility matrix](docs/compatibility.md). See also
the [scenario guide](docs/scenarios.md), [downstream testing guide](docs/testing.md),
[architecture](docs/architecture.md), [security notes](docs/security.md), and
[limitations](docs/limitations.md).

If the checked-out repository defines additional commands, treat `pyproject.toml` and the continuous-integration workflow as the source of truth.

## Project status

**Stable 1.0 release.** The supported API and scenario behavior are documented in the compatibility
matrix and follow semantic versioning. Mocktopus remains intentionally focused rather than growing
into a general-purpose model simulator.

Bug reports, compatibility examples, small fixtures, and focused pull requests are welcome. Please avoid expanding the project into a general-purpose model simulator; compactness and predictability are features.

## Contributing

1. Open an issue or short discussion for substantial behavior changes.
2. Keep changes small and test deterministic behavior as well as the happy path.
3. Add or update protocol-level tests for response shapes and streaming events.
4. Run the test, lint, formatting, and type-check commands before submitting a pull request.
5. By contributing, you agree that your contribution is provided under the repository's 0BSD license.

There is no contributor license agreement and no required copyright assignment.

## License

Mocktopus is released under the [BSD Zero Clause License](LICENSE), usually abbreviated **0BSD**.

The license covers the entire repository, including source code, tests, fixtures, examples, documentation, and other project files. The **Mocktopus** name, logo, mascot, and related artwork may also be freely used, copied, modified, and redistributed for any purpose, with or without fee and without an attribution requirement.

In short: take the code, take the docs, take the name, take the little octopus. Build something useful.
