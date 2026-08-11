from __future__ import annotations

import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager

import httpx
import pytest


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


@contextmanager
def server(*extra_arguments: str) -> Iterator[str]:
    port = free_port()
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "cuttlefish",
            "serve",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
            *extra_arguments,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    base_url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if process.poll() is not None:
                stdout, stderr = process.communicate()
                raise RuntimeError(f"server exited early\n{stdout}\n{stderr}")
            try:
                if httpx.get(f"{base_url}/ready", timeout=0.2).status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.03)
        else:
            raise RuntimeError("server did not become ready")
        yield base_url
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


@pytest.mark.socket
def test_real_socket_stream_is_incremental_and_cancellable() -> None:
    with server() as base_url:
        request = {
            "model": "cuttlefish/eliza-slow",
            "stream": True,
            "messages": [{"role": "user", "content": "My stream is slow."}],
        }
        started = time.monotonic()
        with httpx.stream(
            "POST", f"{base_url}/v1/chat/completions", json=request, timeout=5
        ) as response:
            assert response.status_code == 200
            assert response.headers["x-accel-buffering"] == "no"
            lines = response.iter_lines()
            first = next(line for line in lines if line.startswith("data: "))
            first_elapsed = time.monotonic() - started
            next(line for line in lines if line.startswith("data: "))
            second_elapsed = time.monotonic() - started
            assert "chat.completion.chunk" in first
            assert 0.35 <= first_elapsed < 2
            assert second_elapsed > first_elapsed
            # Leaving the context closes the socket before the remaining delayed chunks.
        assert httpx.get(f"{base_url}/health").status_code == 200


@pytest.mark.socket
def test_cli_bearer_token_protects_real_server() -> None:
    with server("--bearer-token", "socket-secret") as base_url:
        assert httpx.get(f"{base_url}/health").status_code == 200
        denied = httpx.get(f"{base_url}/v1/models")
        assert denied.status_code == 401
        assert denied.headers["www-authenticate"] == "Bearer"
        authorized = httpx.get(
            f"{base_url}/v1/models",
            headers={"Authorization": "Bearer socket-secret"},
        )
        assert authorized.status_code == 200
