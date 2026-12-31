"""Migrate Project node status values to valid ProjectStatus enum members.

Any Project node whose meta.status is missing or not a valid ProjectStatus
value is updated to 'in_progress'.

Usage:
    LINEAGE_DB=/data/lineage.db uv run python scripts/migrate_project_status.py
"""

from __future__ import annotations

import json
import os
import sqlite3

VALID = {"planned", "in_progress", "blocked", "paused", "complete"}
FALLBACK = "in_progress"


def migrate(db_path: str) -> int:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("SELECT id, meta FROM nodes WHERE type = 'Project'")
    rows = cur.fetchall()

    updated = 0
    for row in rows:
        meta = json.loads(row["meta"] or "{}")
        status = meta.get("status", "")
        if status not in VALID:
            print(f"  {row['id'][:8]}…  {status!r:20s} → {FALLBACK!r}")
            meta["status"] = FALLBACK
            cur.execute(
                "UPDATE nodes SET meta = ? WHERE id = ?",
                (json.dumps(meta), row["id"]),
            )
            updated += 1

    conn.commit()
    conn.close()
    return updated


if __name__ == "__main__":
    db_path = os.environ.get("LINEAGE_DB", "lineage.db")
    print(f"Migrating {db_path}")
    n = migrate(db_path)
    print(f"Done — {n} record(s) updated.")
