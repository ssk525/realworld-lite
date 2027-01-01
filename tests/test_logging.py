"""The app must serve requests with its own INFO logging, as it does under uvicorn."""

from __future__ import annotations

import logging
import os
from contextlib import contextmanager

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("RATE_LIMIT", "1000/minute")

from fastapi.testclient import TestClient  # noqa: E402

from app.core.logging import configure_logging  # noqa: E402
from app.main import app  # noqa: E402


@contextmanager
def server_logging():
    """Use the handler the real server installs, instead of the ones pytest adds."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    root.handlers.clear()
    configure_logging()
    root.setLevel(logging.INFO)
    try:
        yield
    finally:
        root.handlers[:] = handlers
        root.setLevel(level)


def test_requests_succeed_and_are_logged_with_their_id(capsys) -> None:
    with server_logging():
        response = TestClient(app).get("/health", headers={"X-Request-ID": "abc-123"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "abc-123"
    assert "request_id=abc-123 | GET /health -> 200" in capsys.readouterr().out


def test_logs_outside_a_request_still_format(capsys) -> None:
    with server_logging():
        logging.getLogger("startup").info("ready")
    assert "request_id=- | ready" in capsys.readouterr().out
