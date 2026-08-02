from __future__ import annotations

import httpx
import pytest

from mocktopus.app import create_app
from mocktopus.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(deterministic=True)


@pytest.fixture
def app(settings: Settings):
    return create_app(settings)


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client


@pytest.fixture
def echo_request() -> dict[str, object]:
    return {
        "model": "mocktopus/echo",
        "messages": [{"role": "user", "content": "Hello, 🐙!"}],
    }
