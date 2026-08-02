from __future__ import annotations

import asyncio
import json
import logging
import secrets
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import ValidationError
from starlette.responses import Response

from mocktopus import __version__
from mocktopus.config import Settings, load_settings
from mocktopus.engine import CompletionEngine, response_body
from mocktopus.errors import MocktopusError
from mocktopus.ids import DefaultRuntimeProvider, RuntimeProvider, stable_digest
from mocktopus.protocol import KNOWN_REQUEST_FIELDS, ChatCompletionRequest
from mocktopus.registry import ModelRegistry
from mocktopus.streaming import generate_sse

LOG = logging.getLogger("mocktopus")
MODEL_CREATED = 1_725_148_800


def _matches_bearer_token(supplied: str, accepted: tuple[str, ...]) -> bool:
    supplied_bytes = supplied.encode("utf-8")
    return any(
        secrets.compare_digest(supplied_bytes, expected.encode("utf-8")) for expected in accepted
    )


def _error_response(exc: MocktopusError, request_id: str | None = None) -> JSONResponse:
    headers = dict(exc.headers)
    if request_id:
        headers["X-Mocktopus-Request-Id"] = request_id
    return JSONResponse(exc.envelope(), status_code=exc.status, headers=headers)


def _validation_error(exc: ValidationError | RequestValidationError) -> MocktopusError:
    error = exc.errors()[0] if exc.errors() else {}
    location = [str(part) for part in error.get("loc", ()) if part not in {"body", "json"}]
    param = ".".join(location) or None
    message = str(error.get("msg", "Invalid request."))
    return MocktopusError(message, param=param, code="invalid_request")


def create_app(
    settings: Settings | None = None,
    *,
    runtime: RuntimeProvider | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    registry = ModelRegistry.from_settings(settings)
    runtime = runtime or DefaultRuntimeProvider(deterministic=settings.deterministic)
    engine = CompletionEngine(settings, registry, runtime)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.ready = True
        yield
        application.state.ready = False

    app = FastAPI(
        title="Mocktopus",
        version=__version__,
        docs_url="/docs" if settings.enable_docs else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.ready = True
    app.state.settings = settings
    app.state.registry = registry

    @app.exception_handler(MocktopusError)
    async def mocktopus_error_handler(request: Request, exc: MocktopusError) -> JSONResponse:
        return _error_response(exc, getattr(request.state, "mocktopus_request_id", None))

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(
            _validation_error(exc), getattr(request.state, "mocktopus_request_id", None)
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
        LOG.exception("Unhandled Mocktopus error", exc_info=exc)
        public = MocktopusError(
            "Mocktopus encountered an internal error.",
            status=500,
            error_type="server_error",
            code="internal_error",
        )
        return _error_response(public, getattr(request.state, "mocktopus_request_id", None))

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        started = time.monotonic()
        digest = stable_digest(
            {"method": request.method, "path": request.url.path, "time": time.time_ns()}
        )
        request_id = runtime.request_id(digest)
        request.state.mocktopus_request_id = request_id
        if settings.authentication_enabled and request.url.path.startswith("/v1/"):
            authorization = request.headers.get("authorization", "")
            scheme, separator, supplied = authorization.partition(" ")
            valid = (
                bool(separator)
                and scheme.lower() == "bearer"
                and bool(supplied)
                and _matches_bearer_token(supplied, settings.accepted_bearer_tokens)
            )
            if not valid:
                return _error_response(
                    MocktopusError(
                        "Invalid authentication credentials.",
                        status=401,
                        error_type="authentication_error",
                        code="invalid_api_key",
                        headers={"WWW-Authenticate": "Bearer"},
                    ),
                    request_id,
                )
        response = await call_next(request)
        response.headers.setdefault("X-Mocktopus-Request-Id", request_id)
        LOG.info(
            "%s %s status=%s duration_ms=%.1f request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            (time.monotonic() - started) * 1000,
            request_id,
        )
        return response

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready")
    async def ready(request: Request) -> JSONResponse:
        if not request.app.state.ready:
            return JSONResponse({"status": "not_ready"}, status_code=503)
        return JSONResponse({"status": "ok"})

    def model_object(model_id: str) -> dict[str, Any]:
        return {
            "id": model_id,
            "object": "model",
            "created": MODEL_CREATED,
            "owned_by": "mocktopus",
        }

    @app.get("/v1/models")
    async def list_models() -> dict[str, Any]:
        return {"object": "list", "data": [model_object(scenario.id) for scenario in registry]}

    @app.get("/v1/models/{model_id:path}")
    async def retrieve_model(model_id: str) -> dict[str, Any]:
        if registry.get(model_id) is None:
            raise MocktopusError(
                f"The model '{model_id}' does not exist.",
                status=404,
                param="model",
                code="model_not_found",
            )
        return model_object(model_id)

    @app.post("/v1/chat/completions")
    async def chat_completions(http_request: Request) -> Response:
        content_length = http_request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > settings.max_request_bytes:
                    raise MocktopusError(
                        "Request body is too large.", status=413, code="request_too_large"
                    )
            except ValueError as exc:
                raise MocktopusError(
                    "Invalid Content-Length header.", code="invalid_header"
                ) from exc
        body = await http_request.body()
        if len(body) > settings.max_request_bytes:
            raise MocktopusError("Request body is too large.", status=413, code="request_too_large")
        try:
            raw = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise MocktopusError(
                "Request body must be valid UTF-8 JSON.", code="invalid_json"
            ) from exc
        if not isinstance(raw, dict):
            raise MocktopusError("Request body must be a JSON object.", code="invalid_json")
        unknown = sorted(set(raw) - KNOWN_REQUEST_FIELDS)
        if unknown and settings.strictness == "strict":
            raise MocktopusError(
                f"Unsupported request field(s): {', '.join(unknown)}.",
                param=unknown[0],
                code="unsupported_parameter",
            )
        try:
            parsed = ChatCompletionRequest.model_validate(raw)
        except ValidationError as exc:
            raise _validation_error(exc) from exc
        if len(parsed.messages) > settings.max_messages:
            raise MocktopusError(
                "Too many messages.", param="messages", code="request_limit_exceeded"
            )
        text_size = sum(
            len(message.content)
            if isinstance(message.content, str)
            else len(json.dumps(message.content or []))
            for message in parsed.messages
        )
        if text_size > settings.max_text_characters:
            raise MocktopusError(
                "Message content is too large.", param="messages", code="request_limit_exceeded"
            )
        if len(parsed.tools) > settings.max_tools:
            raise MocktopusError("Too many tools.", param="tools", code="request_limit_exceeded")
        override = (
            http_request.headers.get("X-Mocktopus-Scenario") if settings.scenario_header else None
        )
        plan = await engine.plan(
            parsed,
            request_id=http_request.state.mocktopus_request_id,
            scenario_override=override,
        )
        if plan.timing.request_delay_ms:
            await asyncio.sleep(plan.timing.request_delay_ms / 1000)
        headers = {
            "X-Mocktopus-Request-Id": http_request.state.mocktopus_request_id,
            "X-Mocktopus-Model": parsed.model,
            "X-Mocktopus-Scenario": override or parsed.model,
        }
        if unknown and settings.strictness == "diagnostic":
            headers["X-Mocktopus-Warnings"] = f"ignored-fields={','.join(unknown)}"
        if plan.fault and plan.fault.type == "http_error":
            raise MocktopusError(
                plan.fault.message or "Synthetic Mocktopus error.",
                status=plan.fault.status or 500,
                error_type=plan.fault.error_type or "server_error",
                code=plan.fault.code or "synthetic_error",
                headers=dict(plan.fault.headers),
            )
        if parsed.stream:
            return StreamingResponse(
                generate_sse(
                    plan,
                    include_usage=bool(
                        parsed.stream_options and parsed.stream_options.include_usage
                    ),
                    request=http_request,
                ),
                media_type="text/event-stream",
                headers={**headers, "Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )
        return JSONResponse(response_body(plan), headers=headers)

    return app


app = create_app()
