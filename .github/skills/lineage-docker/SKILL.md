---
name: lineage-docker
description: Manage the print-lineage Docker Compose stack — start, stop, rebuild, and check status. All commands run from tools/ where docker-compose.yml lives.
argument-hint: "up|down|pause|unpause|restart|rebuild|status|logs"
---

# Lineage Docker

Manages the print-lineage Docker Compose stack (`tools/docker-compose.yml`).
Services: `api` (FastAPI, port 8000) and `ui` (Vite dev server, port 5173).

## Commands

When invoked, check the argument and run the matching action below.
If no argument is given, show the current status and ask what the user wants to do.

Run the examples from the root of the intended Git checkout or worktree.
Each Compose command switches to that checkout's `tools/` directory so
Compose uses its config, `.env`, build contexts, and bind mounts.

### up — start services

```bash
(cd tools && docker compose up -d 2>&1)
```

Then verify both are healthy:
```bash
curl -s http://localhost:8000/projects && curl -s -o /dev/null -w "%{http_code}" http://localhost:5173
```

Report the URLs: API → http://localhost:8000, UI → http://localhost:5173

### pause — suspend containers (state preserved)

```bash
(cd tools && docker compose pause 2>&1)
```

Processes are frozen but not removed. Faster to resume than `down`/`up`.

### unpause — resume paused containers

```bash
(cd tools && docker compose unpause 2>&1)
```

### down — stop and remove containers

```bash
(cd tools && docker compose down 2>&1)
```

### restart — stop then start (no rebuild)

Run `down` then `up`.

### rebuild — rebuild images and restart

```bash
(cd tools && docker compose up -d --build 2>&1)
```

Use this after changing Python dependencies, `pyproject.toml`, `package.json`, or either `Dockerfile`.
For source-only changes (`.py`, `.tsx`) the bind-mount picks them up automatically — no rebuild needed.

### status — show running containers and ports

```bash
(cd tools && docker compose ps 2>&1)
```

Also check if ports are reachable:
```bash
curl -s -o /dev/null -w "api:%{http_code}" http://localhost:8000/projects
curl -s -o /dev/null -w " ui:%{http_code}" http://localhost:5173
```

### logs — tail recent logs (default: both services, last 50 lines)

```bash
(cd tools && docker compose logs --tail=50 2>&1)
```

If the user specifies a service (`logs api` or `logs ui`), append the service
name, for example:
```bash
(cd tools && docker compose logs --tail=50 api 2>&1)
```

## Rebuild and run from a feature worktree

Use this procedure when the user needs to exercise unmerged branch code rather
than the primary checkout. Run every Compose command from the selected
worktree's `tools/` directory so the Docker build context and source mounts
come from that branch.

1. Resolve the selected worktree and its primary checkout. Confirm the
   worktree is the intended branch before rebuilding:

   ```bash
   WORKTREE="$(git rev-parse --show-toplevel)"
   PRIMARY_WORKTREE="$(
     git worktree list --porcelain |
       awk '/^worktree / { print substr($0, 10); exit }'
   )"
   git -C "$WORKTREE" status --short
   git -C "$WORKTREE" branch --show-current
   ```

2. Compose requires `tools/.env` for both services. Never copy, print, source,
   or commit the primary checkout's credentials. If the feature worktree has
   no local `.env`, create an ignored symlink to the canonical file instead:

   ```bash
   CANONICAL_ENV="$PRIMARY_WORKTREE/tools/.env"
   test -f "$CANONICAL_ENV"
   if [ ! -e "$WORKTREE/tools/.env" ] && [ ! -L "$WORKTREE/tools/.env" ]; then
     ln -s "$CANONICAL_ENV" "$WORKTREE/tools/.env"
   fi
   ```

   Do not replace an existing worktree `.env`. Remove a symlink created by this
   procedure only after `docker compose down`, if it is no longer needed.

3. Rebuild and start the selected branch. Compose projects from sibling
   worktrees share the default `tools` project name and fixed ports `8000` and
   `5173`; do not run the primary and feature-worktree stacks at the same time.
   This command recreates that local stack with the selected branch:

   ```bash
   cd "$WORKTREE/tools"
   docker compose up -d --build
   ```

4. If API startup reports `PermissionError` for `/logs/api/api.log` or
   `/data/lineage.db.app.lock`, a prior root-owned bind mount created the
   ignored log or worktree-local data directory with incompatible ownership.
   Repair only the affected mounted paths through disposable root containers,
   then restart the normal non-root services:

   ```bash
   docker run --rm --user root \
     -v "$WORKTREE/tools/logs/api:/logs/api" \
     --entrypoint sh tools-api \
     -c 'chown -R 1000:1000 /logs/api'
   docker run --rm --user root \
     -v "$WORKTREE/tools/logs/ui:/logs/ui" \
     --entrypoint sh tools-ui \
     -c 'chown -R 1000:1000 /logs/ui'
   docker run --rm --user root \
     -v "$WORKTREE/data:/data" \
     --entrypoint sh tools-api \
     -c 'chown -R 1000:1000 /data'
   docker compose restart api ui
   ```

   Do not use `docker compose run` for the UI repair: its development
   entrypoint starts Vite instead of executing the one-shot ownership command.

5. Wait for both services before handing off the URLs:

   ```bash
   for attempt in $(seq 1 30); do
     if curl --fail --silent http://localhost:8000/projects >/dev/null &&
       curl --fail --silent http://localhost:5173 >/dev/null; then
       docker compose ps
       break
     fi
     sleep 2
   done
   ```

   The Compose `../data` bind mount is resolved relative to the selected
   worktree. Confirm it contains the intended test data before running scanner
   operations.

## Prerequisites check

Before any command, verify that the selected checkout has a `tools/.env` file:
```bash
test -f tools/.env || echo "MISSING: tools/.env"
```

If `tools/.env` does not exist and is not a symlink, copy the example from
the same checkout first:
```bash
cp tools/.env.example tools/.env
```

## Quick reference

| When to use | Command |
|---|---|
| First time, or after Dockerfile / dependency changes | `rebuild` |
| Day-to-day start | `up` |
| Step away briefly (resume fast) | `pause` / `unpause` |
| End of session | `down` |
| Source code changes (.py, .tsx) | nothing — bind-mount hot-reloads |
| Something broken, want fresh start | `down` then `rebuild` |
| Scanner path inside container | `POST /scan {"root": "/data"}` |
