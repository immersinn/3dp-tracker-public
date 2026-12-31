"""Tests for logging behaviour: global exception handler and scanner resilience."""

import logging

import pytest
from fastapi.testclient import TestClient

from lineage.api import app
from lineage.scanner import scan_directory


def _managed_handlers():
    root = logging.getLogger()
    return [
        handler
        for handler in root.handlers
        if getattr(handler, "_lineage_logging_handler", False)
    ]


@pytest.fixture
def error_client(tmp_path, monkeypatch):
    """TestClient configured NOT to re-raise server exceptions.

    This lets us inspect the 500 JSON response instead of getting a Python
    exception in the test process.
    """
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("LINEAGE_DB", db_path)

    import lineage.api as api_mod

    api_mod.DB_PATH = db_path
    api_mod._graph = type(api_mod._graph)()

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ---------------------------------------------------------------------------
# Global exception handler
# ---------------------------------------------------------------------------


def test_configure_logging_is_idempotent(tmp_path, monkeypatch):
    """Reconfiguring logging does not duplicate managed handlers."""
    import lineage.api as api_mod

    root = logging.getLogger()
    original_handlers = _managed_handlers()
    for handler in original_handlers:
        root.removeHandler(handler)
        handler.close()

    try:
        monkeypatch.setenv("LOG_DIR", str(tmp_path))
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        api_mod._configure_logging()
        assert len(_managed_handlers()) == 2
        assert root.level == logging.DEBUG

        monkeypatch.setenv("LOG_LEVEL", "ERROR")
        api_mod._configure_logging()
        assert len(_managed_handlers()) == 2
        assert root.level == logging.ERROR
    finally:
        for handler in _managed_handlers():
            root.removeHandler(handler)
            handler.close()


def test_configure_logging_removes_stale_file_handler_on_log_dir_change(
    tmp_path, monkeypatch
):
    """If LOG_DIR changes between reconfigurations, the old file handler
    (pointing at the previous directory's api.log) must be closed and
    removed rather than left attached alongside the new one."""
    import lineage.api as api_mod

    root = logging.getLogger()
    original_handlers = _managed_handlers()
    for handler in original_handlers:
        root.removeHandler(handler)
        handler.close()

    old_dir = tmp_path / "old"
    new_dir = tmp_path / "new"

    try:
        monkeypatch.setenv("LOG_DIR", str(old_dir))
        api_mod._configure_logging()
        old_file_handlers = [
            h
            for h in _managed_handlers()
            if getattr(h, "_lineage_logging_kind", "") == "file"
        ]
        assert len(old_file_handlers) == 1
        old_base_filename = old_file_handlers[0].baseFilename

        monkeypatch.setenv("LOG_DIR", str(new_dir))
        api_mod._configure_logging()
        new_file_handlers = [
            h
            for h in _managed_handlers()
            if getattr(h, "_lineage_logging_kind", "") == "file"
        ]
        # Exactly one file handler remains — the stale one was removed, not
        # left dangling alongside the new one.
        assert len(new_file_handlers) == 1
        assert new_file_handlers[0].baseFilename != old_base_filename
    finally:
        for handler in _managed_handlers():
            root.removeHandler(handler)
            handler.close()


def test_log_namer_renames_daily_rotation_suffix():
    """`_log_namer` rewrites TimedRotatingFileHandler's default
    'api.log.2026-06-22' suffix into '2026-06-22.log'."""
    import lineage.api as api_mod

    renamed = api_mod._log_namer("/var/log/lineage/api.log.2026-06-22")
    assert renamed.endswith("2026-06-22.log")
    assert "api.log." not in renamed


def test_log_namer_returns_unchanged_name_without_rotation_suffix():
    """A name without the '.log.' rotation marker is returned unchanged."""
    import lineage.api as api_mod

    assert api_mod._log_namer("plain-name.txt") == "plain-name.txt"


def test_unhandled_exception_returns_500_json(error_client, monkeypatch):
    """An unexpected exception in a route returns a generic 500 JSON body."""
    import lineage.api as api_mod

    def boom(*_args, **_kwargs):
        raise RuntimeError("simulated database failure")

    # Patch the name as bound in the api module (imported via `from .db import list_nodes`)
    monkeypatch.setattr(api_mod, "list_nodes", boom)

    resp = error_client.get("/nodes")

    assert resp.status_code == 500
    assert resp.json() == {"detail": "Internal server error"}


def test_unhandled_exception_is_logged_at_error(error_client, monkeypatch, caplog):
    """The global handler logs the exception at ERROR level with the traceback."""
    import lineage.api as api_mod

    def boom(*_args, **_kwargs):
        raise RuntimeError("traceback canary")

    monkeypatch.setattr(api_mod, "list_nodes", boom)

    with caplog.at_level(logging.ERROR, logger="lineage.api"):
        error_client.get("/nodes")

    # The exception message lands in exc_info, not in the log record message field.
    # caplog.text renders the full formatted output including the traceback string.
    assert "traceback canary" in caplog.text
    error_records = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(error_records) >= 1


def test_http_exception_not_caught_by_global_handler(error_client):
    """HTTPException (404, etc.) still returns its normal status, not 500."""
    resp = error_client.get("/nodes/does-not-exist")
    assert resp.status_code == 404
    # Body should be a FastAPI 404, not our generic 500 body
    assert resp.json() != {"detail": "Internal server error"}


# ---------------------------------------------------------------------------
# Scanner resilience
# ---------------------------------------------------------------------------


def test_scan_malformed_zip_does_not_raise(tmp_path):
    """A corrupt .3mf file (invalid zip) is handled gracefully, not raised."""
    bad = tmp_path / "corrupt.3mf"
    bad.write_bytes(b"this is not a zip file")

    # Must not raise; the scanner falls back to classifying the file as cad_file.
    result = scan_directory(tmp_path)
    assert isinstance(result, list)


def test_scan_malformed_zip_logs_warning(tmp_path, caplog):
    """A corrupt .3mf file produces a WARNING log line, not silence."""
    bad = tmp_path / "corrupt.3mf"
    bad.write_bytes(b"garbage")

    with caplog.at_level(logging.WARNING, logger="lineage.scanner"):
        scan_directory(tmp_path)

    warning_messages = [
        r.message for r in caplog.records if r.levelno == logging.WARNING
    ]
    assert any("corrupt.3mf" in m for m in warning_messages)


def test_scan_continues_after_bad_file(tmp_path):
    """Scan processes remaining files after a bad one."""
    (tmp_path / "bad.3mf").write_bytes(b"garbage")
    (tmp_path / "good.gcode").write_text("; generated by OrcaSlicer\nG28\n")

    result = scan_directory(tmp_path)
    paths = [s.path for s in result]
    assert any("good.gcode" in p for p in paths)


def test_scan_unreadable_gcode_does_not_raise(tmp_path):
    """A gcode file that raises on read is logged and does not raise."""
    gcode = tmp_path / "unreadable.gcode"
    gcode.write_text("G28\n")
    gcode.chmod(0o000)

    try:
        result = scan_directory(tmp_path)
        # May or may not include the file, but must not raise
        assert isinstance(result, list)
    finally:
        gcode.chmod(0o644)


# ---------------------------------------------------------------------------
# Request logging middleware
# ---------------------------------------------------------------------------


def test_request_middleware_logs_method_path_status(error_client, caplog):
    """Every request produces an INFO log with method, path, and status_code."""
    with caplog.at_level(logging.INFO, logger="lineage.api"):
        error_client.get("/projects")

    request_records = [
        r
        for r in caplog.records
        if "method" in r.__dict__ and "status_code" in r.__dict__
    ]
    assert len(request_records) >= 1
    rec = request_records[0]
    assert rec.__dict__["method"] == "GET"
    assert rec.__dict__["path"] == "/projects"
    assert rec.__dict__["status_code"] == 200
    assert "duration_ms" in rec.__dict__
