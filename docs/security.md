# Security and operational limits

Cuttlefish is development and test infrastructure. Do not expose an unrestricted instance to the
public internet, especially one with scenario overrides or fault injection enabled.

The server bounds request bytes, message count, cumulative message content, tool count, tool-schema
depth, and generated output. It uses safe YAML loading, performs no outbound calls, executes no tools,
does not evaluate prompt or configuration code, and does not log prompt content by default. The
container runs as a non-root user and CORS is not enabled by default.

Bearer authentication is optional and applies to every `/v1` route, independent of the selected
model. Configure one token with `CUTTLEFISH_BEARER_TOKEN` or `cuttlefish serve --bearer-token TOKEN`.
Clients must send the exact value as `Authorization: Bearer TOKEN`. Token comparison is timing-safe,
failed requests return HTTP 401 with `WWW-Authenticate: Bearer`, and `/health` plus `/ready` remain
available for orchestration probes.

Prefer the environment variable over the CLI option when process arguments are visible to other
users. These are test credentials, not provider secrets. The older `CUTTLEFISH_REQUIRE_API_KEY` and
comma-separated `CUTTLEFISH_API_KEYS` settings remain supported for compatibility.
