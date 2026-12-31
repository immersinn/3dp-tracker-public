# Change: Add Comprehensive Logging

## Why

The backend is completely silent — no request logging, no mutation audit trail,
no startup/shutdown messages, and two `except Exception: pass` blocks in
`scanner.py` that silently discard scan failures. The frontend swallows every
API error in empty catch blocks, gives the user no visible feedback on failure,
and has no error boundary (a single unhandled throw crashes the entire app with
a blank screen).

This makes debugging slow: there is no trail of what happened, no timing data,
and no indication when something goes wrong. The scanner silence is a data
integrity risk — a failed scan looks identical to a successful one.

## What Changes

### Backend (`tools/print-lineage/`)

**Logging configuration**
- New: `_configure_logging()` in `api.py` — stdlib `logging` with a
  `python-json-logger`-compatible JSON formatter. Level controlled by
  `LOG_LEVEL` env var (default `INFO`). One log record = one JSON line.
- The JSON line includes: `timestamp`, `level`, `name`, `message`, plus any
  structured fields bound per-call.

**Request middleware**
- New: `LoggingMiddleware` (Starlette `BaseHTTPMiddleware`) in `api.py`.
  Logs every request at INFO with: `method`, `path`, `status_code`,
  `duration_ms`.

**Global exception handler**
- New: `@app.exception_handler(Exception)` — catches unhandled exceptions,
  logs at ERROR with `exc_info=True`, and returns a plain `500` JSON response.
  Prevents raw tracebacks leaking to clients.

**Scanner fix**
- Modified: `scanner.py` — replace both `except Exception: pass` blocks with
  `logger.warning("...", exc_info=True)`. Scan failures are now visible in
  logs.

**Startup/shutdown logging**
- Modified: `lifespan()` in `api.py` — log DB path and loaded node count at
  startup; log clean shutdown at INFO.

**Mutation audit trail**
- Modified: `graph.py` — log node/edge create, update, and delete at INFO with
  the node/edge id, type, and label. Level is INFO so the audit trail is always
  visible without setting `LOG_LEVEL=DEBUG`.

### Frontend (`tools/print-lineage-ui/`)

**Error boundary**
- New: `src/components/ErrorBoundary.tsx` — React class component wrapping
  `<App />` in `main.tsx`. Catches render errors; shows a minimal fallback UI
  with the error message. Calls `console.error` with the error and component
  stack.

**API error logging**
- Modified: `src/api/client.ts` `req()` — before re-throwing on a non-OK
  response, call `console.error('[API]', method, path, '→', status)` so every
  failed request appears in DevTools.

**Toast notification system**
- New: `src/components/Toast.tsx` — auto-dismiss toast component (4 s). Pure
  Tailwind + React state, no new library. Renders fixed-position in bottom-right.
- New: `src/hooks/useToast.ts` — `useToast()` hook providing `showToast(msg,
  level)`. Level is `error | warn | info`.
- New: `src/context/ToastContext.tsx` — context provider wrapping the app so
  any page can call `useToast()` without prop-drilling.

**Fix empty catch blocks**
- Modified: `src/pages/Projects.tsx` — replace `catch(() => {})` with
  `showToast('Failed to load project statuses', 'error')`.
- Modified: `src/pages/ProjectDetail.tsx` — replace silent catches with toast
  calls on status-options and related-node fetch failures.
- Modified: `src/pages/Search.tsx` — replace swallowed catch with toast on
  search failure.
- Modified: `src/pages/PrintLog.tsx` — replace any silent catches with toast
  calls.

**Dev-mode verbose logging**
- New: `src/lib/logger.ts` — thin wrapper: `log.debug(...)` calls
  `console.debug` only when `import.meta.env.VITE_LOG_LEVEL === 'debug'`.
  `log.error(...)` always calls `console.error`.
- Modified: `tools/print-lineage-ui/.env.example` — add `VITE_LOG_LEVEL=` (empty
  default; set to `debug` locally to enable verbose output).

## Constraints and Notes

- No new Python dependencies: stdlib `logging` is sufficient; JSON output is
  achieved with a custom `logging.Formatter` subclass (20 lines). `python-json-logger`
  is explicitly out of scope to keep the dependency surface small.
- No new npm dependencies: toast system built from Tailwind + React.
- Log output goes to stdout only (captured by Docker / uvicorn). No file
  rotation, no remote sink — out of scope.
- `LOG_LEVEL` env var must be added to `tools/.env.example` and the Docker
  Compose `api` service environment block.

## Impact

- Affected specs: `print-lineage` (backend API + scanner behaviour; frontend
  error UX)
- Affected code:
  - `tools/print-lineage/src/lineage/api.py`
  - `tools/print-lineage/src/lineage/graph.py`
  - `tools/print-lineage/src/lineage/scanner.py`
  - `tools/print-lineage-ui/src/main.tsx`
  - `tools/print-lineage-ui/src/api/client.ts`
  - `tools/print-lineage-ui/src/pages/Projects.tsx`
  - `tools/print-lineage-ui/src/pages/ProjectDetail.tsx`
  - `tools/print-lineage-ui/src/pages/Search.tsx`
  - `tools/print-lineage-ui/src/pages/PrintLog.tsx`
  - `tools/.env.example`
  - `tools/docker-compose.yml`
- No schema migrations required.
- No breaking API changes.
- No impact on `add-make-project-lifecycle` (deferred, no code written).
