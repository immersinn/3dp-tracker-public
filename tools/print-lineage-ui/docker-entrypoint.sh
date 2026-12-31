#!/bin/sh
set -e

LOG_DIR="${LOG_DIR:-/logs/ui}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/$(date +%Y-%m-%d).log"

exec pnpm dev --host 0.0.0.0 2>&1 | tee "$LOG_FILE"
