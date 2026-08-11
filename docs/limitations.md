# Limitations

- Generated content is synthetic and does not represent the semantics, quality, safety, or factual
  behavior of a real model.
- Token counts and output budgets are approximate.
- Cuttlefish supports a focused Chat Completions subset, one choice, and function tools only.
- Non-text content parts are ignored in lenient mode and rejected in strict mode.
- Tool argument generation implements a deliberately small, bounded JSON Schema subset.
- A graceful early end without `[DONE]` exercises interrupted-stream parsing; exact TCP reset and
  malformed UTF-8 behavior depend on lower-level network tooling and are not built-in aliases in 0.1.
- Provider APIs evolve. Compatibility changes are deliberate and versioned rather than copied
  automatically.
