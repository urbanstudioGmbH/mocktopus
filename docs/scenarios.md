# Scenarios

The request `model` selects an immutable scenario. Built-ins are always available; custom YAML
models replace a built-in with the same ID or add a new ID. Configuration is validated before the
server begins accepting traffic.

## Built-in models

| Model | Behavior |
| --- | --- |
| `mocktopus/eliza` | Deterministic reflective conversation. |
| `mocktopus/eliza-german` | Deterministic reflective conversation in German. |
| `mocktopus/eliza-french` | Deterministic reflective conversation in French. |
| `mocktopus/echo` | Echoes the latest user text. |
| `mocktopus/fixed` | Fixed smoke-test sentence. |
| `mocktopus/json` | Stable JSON assistant content. |
| `mocktopus/tool-call` | Deterministically selects a supplied function and generates arguments. |
| `mocktopus/eliza-slow` | English ELIZA response with first-token and inter-chunk delays. |
| `mocktopus/eliza-slow-german` | German ELIZA response with the same delays. |
| `mocktopus/eliza-slow-french` | French ELIZA response with the same delays. |
| `mocktopus/error-400`, `-401`, `-403`, `-408`, `-409`, `-429`, `-500`, `-502`, `-503`, `-504` | Normalized synthetic HTTP errors. |
| `mocktopus/broken-stream` | Emits one chunk and ends without `[DONE]`. |

## Custom YAML

```yaml
server:
  default_model: mocktopus/demo
  strictness: lenient

streaming:
  chunker: word
  first_token_delay_ms: 0
  inter_chunk_delay_ms: 0

models:
  mocktopus/demo:
    strategy: fixed
    config:
      content: "A deterministic response."

  mocktopus/refund:
    strategy: scripted
    config:
      steps:
        - exact: "Refund ORD-123"
          reply: "The refund has been queued."
        - exact: "Look up ORD-123"
          tool_call:
            name: lookup_order
            arguments:
              order_id: ORD-123
        - regex: "^Status [A-Z0-9-]+$"
          reply: "The order is processing."
      fallback: "No scripted response matched."

  mocktopus/throttled:
    strategy: fixed
    config:
      content: unused
    fault:
      type: http_error
      status: 429
      error_type: rate_limit_error
      code: rate_limit_exceeded
      message: Synthetic rate limit.
      headers:
        Retry-After: "1"
```

Load and validate it with:

```bash
mocktopus validate-config ./mocktopus.yaml
mocktopus serve --config ./mocktopus.yaml
```

Available strategies are `eliza`, `eliza_german`, `eliza_french`, `echo`, `fixed`, `json`,
`tool_call`, and `scripted`. Scenario configuration is data only: it cannot import Python, evaluate
code, execute tools, or access the network.

The optional `X-Mocktopus-Scenario` override is disabled by default. Set
`MOCKTOPUS_SCENARIO_HEADER=true` only in a controlled test harness.
