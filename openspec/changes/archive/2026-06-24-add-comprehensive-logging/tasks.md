# Tasks: Add Comprehensive Logging

## 0. Start
- [x] 0.1 Check out change and mark as in progress

## 1. Backend — logging infrastructure

- [x] 1.1 Add `JsonFormatter` class to `api.py` — formats stdlib `LogRecord` as
      a single JSON line with `timestamp`, `level`, `name`, `message` fields.
- [x] 1.2 Add `_configure_logging()` in `api.py` — reads `LOG_LEVEL` env var
      (default `INFO`), attaches `JsonFormatter` to the root logger, and
      suppresses uvicorn's duplicate access log.
- [x] 1.3 Call `_configure_logging()` before `app = FastAPI(...)`.

## 2. Backend — request middleware

- [x] 2.1 Add `LoggingMiddleware(BaseHTTPMiddleware)` to `api.py` — captures
      start time before calling next, logs after response with `method`, `path`,
      `status_code`, `duration_ms`.
- [x] 2.2 Register middleware on `app` (after CORS, before routes).

## 3. Backend — global exception handler

- [x] 3.1 Add `@app.exception_handler(Exception)` in `api.py` — logs at ERROR
      with `exc_info=True`, returns `{"detail": "Internal server error"}` with
      status 500.

## 4. Backend — scanner fix

- [x] 4.1 Replace first `except Exception: pass` in `scanner.py` (zip read
      failure) with `logger.warning("scan: failed to read zip %s", path, exc_info=True)`.
- [x] 4.2 Replace second `except Exception: pass` in `scanner.py` (file
      classification failure) with `logger.warning("scan: error classifying %s", path, exc_info=True)`.

## 5. Backend — startup/shutdown logging

- [x] 5.1 In `lifespan()`, log at startup: DB path, node count after `_graph.load()`.
- [x] 5.2 In `lifespan()`, log at shutdown: clean shutdown message.

## 6. Backend — mutation audit trail

- [x] 6.1 Add INFO log in `graph.py` `add_node()` — `"node created id=%s type=%s label=%s"`.
- [x] 6.2 Add INFO log in `graph.py` `update_node()` — `"node updated id=%s"`.
- [x] 6.3 Add INFO log in `graph.py` `delete_node()` — `"node deleted id=%s"`.
- [x] 6.4 Add INFO log in `graph.py` `add_edge()` — `"edge created id=%s type=%s from=%s to=%s"`.
- [x] 6.5 Add INFO log in `graph.py` `delete_edge()` — `"edge deleted id=%s"`.

## 7. Backend — config / environment

- [x] 7.1 Add `LOG_LEVEL=INFO` to `tools/.env.example`.
- [x] 7.2 Add `LOG_LEVEL` to the `api` service `environment:` block in
      `tools/docker-compose.yml`.

## 8. Frontend — error boundary

- [x] 8.1 Create `src/components/ErrorBoundary.tsx` — class component with
      `componentDidCatch` calling `console.error`, and a fallback UI showing
      the error message.
- [x] 8.2 Wrap `<App />` in `src/main.tsx` with `<ErrorBoundary>`.

## 9. Frontend — API error logging

- [x] 9.1 In `src/api/client.ts` `req()`, add `console.error('[API]', method,
      path, '→', res.status)` before `throw new Error(...)`.

## 10. Frontend — toast system

- [x] 10.1 Create `src/context/ToastContext.tsx` — context holding toast list
       and `showToast(message, level)` function.
- [x] 10.2 Create `src/hooks/useToast.ts` — `useToast()` hook consuming the
       context.
- [x] 10.3 Create `src/components/Toast.tsx` — renders the fixed-position toast
       stack; each toast auto-dismisses after 4 s. Style: Tailwind, three
       variants (`error` = red, `warn` = yellow, `info` = indigo).
- [x] 10.4 Wrap `<App />` in `src/main.tsx` with `<ToastProvider>` (outside
       `<ErrorBoundary>`).

## 11. Frontend — fix empty catch blocks

- [x] 11.1 `src/pages/Projects.tsx` — replace `catch(() => {})` on status-options
       fetch with `catch((e) => showToast('Failed to load project statuses', 'error'))`.
- [x] 11.2 `src/pages/ProjectDetail.tsx` — replace `catch(() => {})` on status-options
       with toast; replace `catch(() => null)` on related-node fetch with toast.
- [x] 11.3 `src/pages/Search.tsx` — replace swallowed catch with toast on search
       failure.
- [x] 11.4 `src/pages/PrintLog.tsx` — audit all catch blocks; replace any silent
       catches with toast calls.

## 12. Frontend — dev-mode logger

- [x] 12.1 Create `src/lib/logger.ts` — exports `log.debug(...)` (no-op unless
       `VITE_LOG_LEVEL=debug`) and `log.error(...)` (always calls `console.error`).
- [x] 12.2 Add `VITE_LOG_LEVEL=` (empty) to `.env.example` in
       `tools/print-lineage-ui/`.

## 13. Tests

- [x] 13.1 Add pytest test: POST to a route that triggers a 500 → assert JSON
       `{"detail": "Internal server error"}` response (verifies global handler).
- [x] 13.2 Add pytest test: `scan_directory` on a path containing a malformed
       zip → assert no exception raised (verifies scanner fix).
- [x] 13.3 Add vitest test for `Toast.tsx` — renders, auto-dismisses after timer.

## 14. Validation

- [x] 14.1 Run `docker compose up -d --build` and verify JSON log lines appear
       in `docker compose logs api`.
- [x] 14.2 Hit `GET /nodes` and confirm request log line in output.
- [x] 14.3 Trigger a 500 (e.g. `curl -X DELETE /nodes/nonexistent-id`) and
       confirm ERROR log line with stack trace.
- [n/a] 14.4 Open UI, trigger an API failure (disable network), confirm toast
       appears and auto-dismisses. (covered by vitest Toast.test.tsx auto-dismiss tests)
- [x] 14.5 Run `uv run pytest` and `pnpm test` — all pass.
- [x] 14.6 Run `uv run ruff check src/` — no violations.
