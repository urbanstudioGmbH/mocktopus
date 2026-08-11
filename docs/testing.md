# Using Cuttlefish in tests

## Local development

```bash
python -m pip install -e .
cuttlefish serve
```

Point an SDK at `http://127.0.0.1:8000/v1`. No key is required unless authentication simulation is
enabled; SDKs that require a non-empty value can use `cuttlefish`.

To exercise authentication handling, start Cuttlefish with
`CUTTLEFISH_BEARER_TOKEN=cuttlefish-secret`, use `cuttlefish-secret` as the SDK API key, and verify missing
or incorrect keys produce HTTP 401.

## pytest fixture

```python
import subprocess
import time

import httpx
import pytest


@pytest.fixture(scope="session")
def cuttlefish_url():
    process = subprocess.Popen(["cuttlefish", "serve", "--port", "8765"])
    try:
        for _ in range(100):
            try:
                if httpx.get("http://127.0.0.1:8765/ready").status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.05)
        yield "http://127.0.0.1:8765/v1"
    finally:
        process.terminate()
        process.wait(timeout=5)
```

## Docker Compose

Use the repository `docker-compose.yml`, or add Cuttlefish beside an application and set:

```yaml
environment:
  OPENAI_BASE_URL: http://cuttlefish:8000/v1
```

## GitHub Actions

```yaml
- name: Start Cuttlefish
  run: |
    docker run -d --name cuttlefish -p 8000:8000 cuttlefish:ci
    for i in $(seq 1 30); do
      curl -fsS http://127.0.0.1:8000/ready && break
      sleep 1
    done
```

Prefer named fault models and explicit seeds in CI. Assert SSE event order, reconstructed content,
tool argument JSON, and `[DONE]` rather than merely checking HTTP 200.

## Cuttlefish's own checks

```bash
ruff format --check .
ruff check .
mypy src
pytest
python -m build
pip-audit
CUTTLEFISH_RUN_CONTAINER_TESTS=1 pytest tests/container
scripts/container-smoke.sh cuttlefish:test
```
