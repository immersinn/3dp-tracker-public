"""Session-scoped live server for smoke tests.

Starts a real uvicorn process on a free port against a fresh temp DB.
All smoke tests in this directory share one server instance.
"""

from __future__ import annotations

import os
import socket
import subprocess
import time
from pathlib import Path

import httpx
import pytest

_PROJECT_ROOT = Path(__file__).parent.parent.parent  # tools/print-lineage/


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def live_server(tmp_path_factory):
    """Yield (base_url, db_path) for a real uvicorn server on a clean temp DB."""
    db_path = str(tmp_path_factory.mktemp("smoke") / "smoke.db")
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"

    proc = subprocess.Popen(
        [
            "uv",
            "run",
            "uvicorn",
            "lineage.api:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        env={**os.environ, "LINEAGE_DB": db_path},
        cwd=str(_PROJECT_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            httpx.get(f"{base_url}/projects", timeout=1)
            break
        except Exception:
            if proc.poll() is not None:
                raise RuntimeError(f"uvicorn exited early (code {proc.returncode})")
            time.sleep(0.25)
    else:
        proc.kill()
        raise RuntimeError(f"Server did not become ready on port {port} within 15s")

    yield base_url, db_path

    proc.terminate()
    proc.wait(timeout=5)
