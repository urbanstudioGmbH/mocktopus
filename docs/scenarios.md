# Scenarios

The request `model` selects an immutable scenario. Built-ins are always available; custom YAML
models replace a built-in with the same ID or add a new ID. Configuration is validated before the
server begins accepting traffic.

## Built-in models

| Model | Behavior |
| --- | --- |
| `cuttlefish/eliza` | Deterministic reflective conversation. |
| `cuttlefish/eliza-german` | Deterministic reflective conversation in German. |
| `cuttlefish/eliza-french` | Deterministic reflective conversation in French. |
| `cuttlefish/echo` | Echoes the latest user text. |
| `cuttlefish/fixed` | Fixed smoke-test sentence. |
| `cuttlefish/json` | Stable JSON assistant content. |
| `cuttlefish/tool-call` | Deterministically selects a supplied function and generates arguments. |
| `cuttlefish/eliza-slow` | English ELIZA response with first-token and inter-chunk delays. |
| `cuttlefish/eliza-slow-german` | German ELIZA response with the same delays. |
| `cuttlefish/eliza-slow-french` | French ELIZA response with the same delays. |
| `cuttlefish/error-400`, `-401`, `-403`, `-408`, `-409`, `-429`, `-500`, `-502`, `-503`, `-504` | Normalized synthetic HTTP errors. |
| `cuttlefish/broken-stream` | Emits one chunk and ends without `[DONE]`. |

## Custom YAML

```yaml
server:
  default_model: cuttlefish/demo
  strictness: lenient

streaming:
  chunker: word
  first_token_delay_ms: 0
  inter_chunk_delay_ms: 0

models:
  cuttlefish/demo:
    strategy: fixed
    config:
      content: "A deterministic response."

  cuttlefish/refund:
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

  cuttlefish/throttled:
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
cuttlefish validate-config ./cuttlefish.yaml
cuttlefish serve --config ./cuttlefish.yaml
```

Available strategies are `eliza`, `eliza_german`, `eliza_french`, `echo`, `fixed`, `json`,
`tool_call`, and `scripted`. Scenario configuration is data only: it cannot import Python, evaluate
code, execute tools, or access the network.

The optional `X-Cuttlefish-Scenario` override is disabled by default. Set
`CUTTLEFISH_SCENARIO_HEADER=true` only in a controlled test harness.
