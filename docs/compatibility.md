# OpenAI Chat Completions compatibility

Cuttlefish implements a focused subset of the OpenAI Chat Completions wire protocol. The
categories below describe version 1.0 behavior; fields not listed are accepted in lenient mode and
rejected in strict mode.

## Request fields

| Field | Status | Behavior |
| --- | --- | --- |
| `model` | Implemented | Required; selects a registered Cuttlefish scenario. |
| `messages` | Implemented | Required; accepts `system`, `developer`, `user`, `assistant`, and `tool`. |
| message string content | Implemented | Used by response strategies. |
| text content parts | Partial | Text is joined; other parts are ignored in lenient mode and rejected in strict mode. |
| prior `tool_calls`, `tool_call_id` | Accepted | Validated and available to scripted history. |
| `stream` | Implemented | Returns SSE chat-completion chunks and `[DONE]`. |
| `stream_options.include_usage` | Implemented | Adds an empty-choices usage chunk before `[DONE]`. |
| `tools` | Implemented | Function definitions are available to the tool-call strategy. |
| `tool_choice` | Partial | `none`, `auto`, `required`, and named function selection are supported by the tool-call strategy. |
| `seed` | Implemented | Selects deterministic strategy variants. |
| `stop` | Implemented | A string or list truncates generated text before the first matching sequence. |
| `max_completion_tokens` | Partial | Applies an approximate four-characters-per-token text budget. |
| `max_tokens` | Partial | Compatibility alias for the same approximate output budget. |
| `n` | Partial | Only `1` is supported; larger values return an error. |
| `response_format: {"type":"json_object"}` | Partial | Ensures assistant content is valid JSON. |
| `temperature`, `top_p` | Accepted and ignored | Validated but generation remains deterministic. |
| `presence_penalty`, `frequency_penalty` | Accepted and ignored | Validated but do not affect generation. |
| `logit_bias`, `user` | Accepted and ignored | Retained only in normalized request data. |
| `logprobs`, `top_logprobs` | Rejected | Version 1.0 does not synthesize log probabilities. |
| unknown fields | Configurable | Ignored in `lenient`, rejected in `strict`, warned in `diagnostic`. |

## Responses and endpoints

| Surface | Status | Notes |
| --- | --- | --- |
| `GET /health`, `GET /ready` | Implemented | Stable `{"status":"ok"}` response. |
| `GET /v1/models` | Implemented | OpenAI list envelope and enabled custom models. |
| `GET /v1/models/{id}` | Implemented | Model object or normalized not-found error. |
| `POST /v1/chat/completions` JSON | Implemented | One choice, text or function tool call, approximate usage. |
| Chat Completions SSE | Implemented | Role, content/tool deltas, terminal reason, optional usage, `[DONE]`. |
| Bearer authentication | Configurable | One server token protects all `/v1` routes; health probes remain open. |
| `choices[n>1]` | Unsupported | Deliberately outside version 1.0. |
| exact provider token counts | Unsupported | Counts are deterministic approximations. |
| multimodal output, audio, logprobs | Unsupported | No placeholder emulation. |
| other OpenAI endpoints | Unsupported | Cuttlefish is not a complete platform emulator. |

The reference shape was checked against the current official
[Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)
and [Models](https://developers.openai.com/api/reference/resources/models/methods/list) API
references while implementing 0.1. Cuttlefish is independently implemented and is not endorsed by
OpenAI.
