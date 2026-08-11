# Changelog

All notable changes to Cuttlefish are documented here.

## Unreleased

- Renamed the project and its complete public contract to Cuttlefish, including the Python package,
  CLI command, model namespace, environment variables, HTTP headers, container examples, and
  documentation.

## 1.0.0 - 2026-08-02

- Initial OpenAI-compatible Chat Completions mock server.
- Deterministic English, German, and French ELIZA models plus echo, fixed, JSON, scripted, and
  tool-call strategies.
- SSE streaming, approximate usage, timing profiles, YAML scenarios, and fault injection.
- Optional server-wide bearer authentication through CLI, environment, or YAML configuration.
- English, German, and French delayed ELIZA models under the `eliza-slow*` names.
- CLI, Python package, non-root container, tests, and operator documentation.
