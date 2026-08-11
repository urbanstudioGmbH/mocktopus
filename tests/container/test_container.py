from __future__ import annotations

import os
import shutil
import subprocess

import pytest


@pytest.mark.container
@pytest.mark.skipif(
    os.getenv("CUTTLEFISH_RUN_CONTAINER_TESTS") != "1", reason="opt-in container smoke"
)
def test_container_image_builds() -> None:
    runtime = shutil.which("docker") or shutil.which("podman")
    if runtime is None:
        pytest.skip("Docker or Podman is required")
    subprocess.run([runtime, "build", "-t", "cuttlefish:test", "."], check=True)
