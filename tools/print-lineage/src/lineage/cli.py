"""CLI entry point: lineage backfill-spool-index."""

from __future__ import annotations

import argparse
import json
import os
import sys

from .db import get_connection, get_node, init_db, update_node
from .migration import (
    LockContentionError,
    MigrationError,
    migrate_print_execution_model,
    render_report,
)
from .models import NodeType, NodeUpdate


def _backfill_spool_index(db_path: str, *, apply: bool) -> None:
    conn = get_connection(db_path)
    init_db(conn)
    try:
        rows = conn.execute(
            "SELECT id, label, meta, created_at FROM nodes WHERE type = ?",
            (NodeType.filament_spool.value,),
        ).fetchall()

        # Find max already-assigned index per triple (so new assignments don't collide)
        max_by_triple: dict[tuple[str, str, str], int] = {}
        unindexed: list[tuple[str, str, str, tuple[str, str, str]]] = []

        for row in rows:
            m = json.loads(row["meta"])
            triple = (
                m.get("brand", ""),
                m.get("material", ""),
                m.get("color", ""),
            )
            idx = m.get("spool_index")
            if isinstance(idx, int):
                if idx > max_by_triple.get(triple, 0):
                    max_by_triple[triple] = idx
            else:
                unindexed.append((row["id"], row["label"], row["created_at"], triple))

        if not unindexed:
            print("No unindexed FilamentSpool nodes found.")
            return

        # Group unindexed spools by triple, sorted by created_at ascending
        groups: dict[tuple[str, str, str], list[tuple[str, str, str]]] = {}
        for node_id, label, created_at, triple in unindexed:
            groups.setdefault(triple, []).append((node_id, label, created_at))
        for nodes in groups.values():
            nodes.sort(key=lambda x: x[2])

        # Build assignment plan
        assignments: list[tuple[str, str, int]] = []
        for triple, nodes in sorted(groups.items()):
            next_idx = max_by_triple.get(triple, 0) + 1
            for node_id, label, _ in nodes:
                assignments.append((node_id, label, next_idx))
                next_idx += 1

        # Print proposal table
        print(f"{'Node ID':<38} {'Label':<30} {'Index'}")
        print("-" * 76)
        for node_id, label, idx in assignments:
            print(f"{node_id:<38} {label:<30} {idx}")

        if not apply:
            n = len(assignments)
            print(f"\nDry-run: {n} node(s) would be updated. Pass --yes to apply.")
            return

        for node_id, label, idx in assignments:
            node = get_node(conn, node_id)
            new_meta = {**node.meta, "spool_index": idx}
            update_node(conn, node_id, NodeUpdate(meta=new_meta))
            print(f"Updated {label!r} → spool_index={idx}")

        print(f"\nDone: {len(assignments)} node(s) updated.")
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(prog="lineage", description="Print Lineage CLI")
    sub = parser.add_subparsers(dest="command")

    bf = sub.add_parser(
        "backfill-spool-index",
        help="Assign spool_index to unindexed FilamentSpool nodes",
    )
    bf.add_argument(
        "--yes",
        action="store_true",
        help="Apply changes (default: dry-run)",
    )
    bf.add_argument(
        "--db",
        default=os.environ.get("LINEAGE_DB", "lineage.db"),
        help="Path to SQLite database",
    )

    migrate = sub.add_parser(
        "migrate-print-execution-model",
        help=(
            "Safely backfill planned-board provenance; report unresolved "
            "and source-conflict findings"
        ),
    )
    migrate.add_argument(
        "--yes",
        action="store_true",
        help="Create a verified backup and add proven source relationships",
    )
    migrate.add_argument(
        "--json",
        action="store_true",
        help="Print the migration inventory as JSON",
    )
    migrate.add_argument(
        "--db",
        default=os.environ.get("LINEAGE_DB", "lineage.db"),
        help="Path to SQLite database",
    )

    args = parser.parse_args()

    if args.command == "backfill-spool-index":
        _backfill_spool_index(args.db, apply=args.yes)
    elif args.command == "migrate-print-execution-model":
        try:
            report = migrate_print_execution_model(args.db, apply=args.yes)
        except LockContentionError as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(3)
        except MigrationError as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(1)
        print(render_report(report, as_json=args.json))
        sys.exit(report.exit_code)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
