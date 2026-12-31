"""Offline backfill for planned-board GCode provenance."""

from __future__ import annotations

import fcntl
import json
import sqlite3
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any


class Classification(StrEnum):
    """Possible outcomes for one GCodeFile provenance backfill."""

    added = "added"
    already_linked = "already_linked"
    unresolved = "unresolved"
    ambiguous = "ambiguous"
    conflict = "conflict"


@dataclass(frozen=True)
class NodeEvidence:
    """Stable identity and current display details for a node."""

    id: str
    type: str
    label: str

    def as_dict(self) -> dict[str, str]:
        return {"id": self.id, "type": self.type, "label": self.label}


@dataclass(frozen=True)
class EdgeEvidence:
    """An exact graph relationship used to classify a backfill record."""

    id: str
    from_id: str
    to_id: str
    edge_type: str
    from_type: str | None
    to_type: str | None

    def as_dict(self) -> dict[str, str | None]:
        return {
            "id": self.id,
            "from_id": self.from_id,
            "to_id": self.to_id,
            "edge_type": self.edge_type,
            "from_type": self.from_type,
            "to_type": self.to_type,
        }


@dataclass(frozen=True)
class MigrationRecord:
    """An auditable proposed source-edge addition or no-change outcome."""

    gcode: NodeEvidence
    candidates: tuple[NodeEvidence, ...]
    source_edge_ids: tuple[str, ...]
    printed_as_edge_ids: tuple[str, ...]
    targets_edge_ids: tuple[str, ...]
    requires_board_edge_ids: tuple[str, ...]
    references_edge_ids: tuple[str, ...]
    affected_print_ids: tuple[str, ...]
    affected_board_ids: tuple[str, ...]
    classification: Classification
    proposed_action: str
    evidence: tuple[EdgeEvidence, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "gcode": self.gcode.as_dict(),
            "candidate_sliced_files": [
                candidate.as_dict() for candidate in self.candidates
            ],
            "edge_ids": {
                "source": list(self.source_edge_ids),
                "printed_as": list(self.printed_as_edge_ids),
                "targets": list(self.targets_edge_ids),
                "requires_board": list(self.requires_board_edge_ids),
                "references": list(self.references_edge_ids),
            },
            "affected": {
                "print_ids": list(self.affected_print_ids),
                "planned_board_ids": list(self.affected_board_ids),
            },
            "classification": self.classification.value,
            "proposed_action": self.proposed_action,
            "evidence": [edge.as_dict() for edge in self.evidence],
        }


@dataclass(frozen=True)
class MigrationReport:
    """The complete source-provenance inventory and its process exit code."""

    records: tuple[MigrationRecord, ...]
    applied: bool = False
    backup_path: Path | None = None

    @property
    def findings(self) -> tuple[MigrationRecord, ...]:
        return tuple(
            record
            for record in self.records
            if record.classification
            in {
                Classification.unresolved,
                Classification.ambiguous,
                Classification.conflict,
            }
        )

    @property
    def added_count(self) -> int:
        return sum(
            record.classification is Classification.added for record in self.records
        )

    @property
    def converted_count(self) -> int:
        """Compatibility alias for callers of the former migration report."""
        return self.added_count

    @property
    def exit_code(self) -> int:
        return 2 if self.findings else 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "applied": self.applied,
            "backup_path": str(self.backup_path) if self.backup_path else None,
            "summary": {
                "total": len(self.records),
                "added": self.added_count,
                "findings": len(self.findings),
            },
            "records": [record.as_dict() for record in self.records],
        }


class MigrationError(Exception):
    """Base class for failures that must leave the source database untouched."""


class DatabaseValidationError(MigrationError):
    """The supplied file is not a usable print-lineage SQLite database."""


class BackupError(MigrationError):
    """The pre-mutation SQLite backup could not be created and verified."""


class LockContentionError(MigrationError):
    """The API or another migration is already holding the advisory lock."""


@dataclass(frozen=True)
class _Node:
    id: str
    type: str
    label: str

    def evidence(self) -> NodeEvidence:
        return NodeEvidence(id=self.id, type=self.type, label=self.label)


@dataclass(frozen=True)
class _Edge:
    id: str
    from_id: str
    to_id: str
    edge_type: str
    props: str
    from_type: str | None
    to_type: str | None

    def evidence(self) -> EdgeEvidence:
        return EdgeEvidence(
            id=self.id,
            from_id=self.from_id,
            to_id=self.to_id,
            edge_type=self.edge_type,
            from_type=self.from_type,
            to_type=self.to_type,
        )


_BUILD_PART = "BuildPart"
_BOARD = "PlannedBoard"
_SLICED = "SlicedFile"
_GCODE = "GCodeFile"
_PRINT = "Print"
_REFERENCES = "REFERENCES"
_REQUIRES_BOARD = "REQUIRES_BOARD"
_TARGETS = "TARGETS"
_EXPORTED_TO = "EXPORTED_TO"
_PRINTED_AS = "PRINTED_AS"
_REQUIRED_COLUMNS = {
    "nodes": {"id", "type", "label"},
    "edges": {"id", "from_id", "to_id", "edge_type", "props"},
}


def _resolved_path(db_path: str | Path) -> Path:
    path = Path(db_path).expanduser().resolve()
    if not path.is_file():
        raise DatabaseValidationError(
            f"Database does not exist or is not a file: {path}"
        )
    return path


def _readonly_connection(path: Path) -> sqlite3.Connection:
    """Open an existing database without creating or changing it."""
    try:
        conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        raise DatabaseValidationError(f"Cannot open SQLite database: {path}") from exc
    conn.row_factory = sqlite3.Row
    return conn


def _validate_connection(conn: sqlite3.Connection) -> None:
    try:
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        missing_tables = set(_REQUIRED_COLUMNS) - tables
        if missing_tables:
            names = ", ".join(sorted(missing_tables))
            raise DatabaseValidationError(
                f"Missing required database table(s): {names}"
            )
        for table, required_columns in _REQUIRED_COLUMNS.items():
            columns = {
                row["name"] for row in conn.execute(f"PRAGMA table_info({table})")
            }
            missing_columns = required_columns - columns
            if missing_columns:
                names = ", ".join(sorted(missing_columns))
                raise DatabaseValidationError(
                    f"Table {table} is missing required column(s): {names}"
                )
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise DatabaseValidationError(f"SQLite integrity check failed: {integrity}")
    except sqlite3.Error as exc:
        raise DatabaseValidationError("Database schema validation failed") from exc


def _load_inventory_data(
    conn: sqlite3.Connection,
) -> tuple[dict[str, _Node], list[_Edge]]:
    nodes = {
        row["id"]: _Node(id=row["id"], type=row["type"], label=row["label"])
        for row in conn.execute("SELECT id, type, label FROM nodes")
    }
    edges = [
        _Edge(
            id=row["id"],
            from_id=row["from_id"],
            to_id=row["to_id"],
            edge_type=row["edge_type"],
            props=row["props"],
            from_type=row["from_type"],
            to_type=row["to_type"],
        )
        for row in conn.execute(
            """SELECT e.id, e.from_id, e.to_id, e.edge_type, e.props,
                      source.type AS from_type, target.type AS to_type
               FROM edges e
               LEFT JOIN nodes source ON source.id = e.from_id
               LEFT JOIN nodes target ON target.id = e.to_id
               ORDER BY e.id"""
        )
    ]
    return nodes, edges


def _is_references(edge: _Edge) -> bool:
    return (
        edge.edge_type == _REFERENCES
        and edge.from_type == _BUILD_PART
        and edge.to_type == _SLICED
    )


def _is_requires_board(edge: _Edge) -> bool:
    return (
        edge.edge_type == _REQUIRES_BOARD
        and edge.from_type == _BUILD_PART
        and edge.to_type == _BOARD
    )


def _is_targets(edge: _Edge) -> bool:
    return (
        edge.edge_type == _TARGETS
        and edge.from_type == _BOARD
        and edge.to_type == _GCODE
    )


def _is_source(edge: _Edge) -> bool:
    return (
        edge.edge_type == _EXPORTED_TO
        and edge.from_type == _SLICED
        and edge.to_type == _GCODE
    )


def _is_printed_as(edge: _Edge) -> bool:
    return (
        edge.edge_type == _PRINTED_AS
        and edge.from_type == _GCODE
        and edge.to_type == _PRINT
    )


def _proposed_action(classification: Classification) -> str:
    actions = {
        Classification.added: (
            "Add SlicedFile--EXPORTED_TO-->GCodeFile; retain canonical "
            "PRINTED_AS and TARGETS edges."
        ),
        Classification.already_linked: (
            "No change; the authoritative candidate already has a source edge."
        ),
        Classification.unresolved: (
            "Preserve canonical edges; no authoritative SlicedFile candidate."
        ),
        Classification.ambiguous: (
            "Preserve canonical edges; multiple authoritative SlicedFile candidates."
        ),
        Classification.conflict: (
            "Preserve canonical edges; source-edge identity or cardinality conflicts "
            "with the authoritative SlicedFile candidate."
        ),
    }
    return actions[classification]


def _record_for_gcode(
    gcode_id: str,
    nodes: dict[str, _Node],
    targets: list[_Edge],
    requires_by_board: dict[str, list[_Edge]],
    references_by_part: dict[str, list[_Edge]],
    sources_by_gcode: dict[str, list[_Edge]],
    prints_by_gcode: dict[str, list[_Edge]],
) -> MigrationRecord:
    candidate_evidence: dict[str, dict[str, _Edge]] = defaultdict(dict)
    requires_evidence: dict[str, _Edge] = {}
    references_evidence: dict[str, _Edge] = {}

    for target in targets:
        for required in requires_by_board[target.from_id]:
            requires_evidence[required.id] = required
            for reference in references_by_part[required.from_id]:
                references_evidence[reference.id] = reference
                candidate_evidence[reference.to_id][target.id] = target
                candidate_evidence[reference.to_id][required.id] = required
                candidate_evidence[reference.to_id][reference.id] = reference

    candidate_ids = sorted(candidate_evidence)
    candidates = tuple(nodes[candidate_id].evidence() for candidate_id in candidate_ids)
    source_edges = sources_by_gcode[gcode_id]
    if len(candidate_ids) == 0:
        classification = Classification.unresolved
    elif len(candidate_ids) > 1:
        classification = Classification.ambiguous
    elif len(source_edges) == 1 and source_edges[0].from_id == candidate_ids[0]:
        classification = Classification.already_linked
    elif source_edges:
        classification = Classification.conflict
    else:
        classification = Classification.added

    evidence = {
        edge.id: edge
        for edge in (
            *targets,
            *prints_by_gcode[gcode_id],
            *source_edges,
            *requires_evidence.values(),
            *references_evidence.values(),
            *(
                edge
                for candidate in candidate_evidence.values()
                for edge in candidate.values()
            ),
        )
    }
    return MigrationRecord(
        gcode=nodes[gcode_id].evidence(),
        candidates=candidates,
        source_edge_ids=tuple(sorted(edge.id for edge in source_edges)),
        printed_as_edge_ids=tuple(
            sorted(edge.id for edge in prints_by_gcode[gcode_id])
        ),
        targets_edge_ids=tuple(sorted(edge.id for edge in targets)),
        requires_board_edge_ids=tuple(sorted(requires_evidence)),
        references_edge_ids=tuple(sorted(references_evidence)),
        affected_print_ids=tuple(
            sorted({edge.to_id for edge in prints_by_gcode[gcode_id]})
        ),
        affected_board_ids=tuple(sorted({edge.from_id for edge in targets})),
        classification=classification,
        proposed_action=_proposed_action(classification),
        evidence=tuple(
            sorted((edge.evidence() for edge in evidence.values()), key=lambda e: e.id)
        ),
    )


def _inventory_from_connection(conn: sqlite3.Connection) -> MigrationReport:
    nodes, edges = _load_inventory_data(conn)
    requires_by_board: dict[str, list[_Edge]] = defaultdict(list)
    references_by_part: dict[str, list[_Edge]] = defaultdict(list)
    targets_by_gcode: dict[str, list[_Edge]] = defaultdict(list)
    sources_by_gcode: dict[str, list[_Edge]] = defaultdict(list)
    prints_by_gcode: dict[str, list[_Edge]] = defaultdict(list)

    for edge in edges:
        if _is_requires_board(edge):
            requires_by_board[edge.to_id].append(edge)
        elif _is_references(edge):
            references_by_part[edge.from_id].append(edge)
        elif _is_targets(edge):
            targets_by_gcode[edge.to_id].append(edge)
        elif _is_source(edge):
            sources_by_gcode[edge.to_id].append(edge)
        elif _is_printed_as(edge):
            prints_by_gcode[edge.from_id].append(edge)

    gcode_ids = sorted(set(targets_by_gcode) | set(prints_by_gcode))
    records = tuple(
        _record_for_gcode(
            gcode_id,
            nodes,
            targets_by_gcode[gcode_id],
            requires_by_board,
            references_by_part,
            sources_by_gcode,
            prints_by_gcode,
        )
        for gcode_id in gcode_ids
    )
    return MigrationReport(records=records)


def inventory_migration(db_path: str | Path) -> MigrationReport:
    """Read and classify planned-board source candidates without writing."""
    path = _resolved_path(db_path)
    conn = _readonly_connection(path)
    try:
        _validate_connection(conn)
        return _inventory_from_connection(conn)
    finally:
        conn.close()


def _backup_filename(path: Path) -> Path:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    return path.with_name(f"{path.name}.backup-{timestamp}")


def _required_table_counts(conn: sqlite3.Connection) -> dict[str, int]:
    return {
        "nodes": conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0],
        "edges": conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0],
    }


def _create_verified_backup(path: Path) -> Path:
    """Create a SQLite-native backup and verify its integrity and row counts."""
    backup_path = _backup_filename(path)
    source = _readonly_connection(path)
    destination: sqlite3.Connection | None = None
    try:
        _validate_connection(source)
        source_counts = _required_table_counts(source)
        destination = sqlite3.connect(backup_path)
        source.backup(destination)
        destination.close()
        destination = None
        verification = _readonly_connection(backup_path)
        try:
            _validate_connection(verification)
            backup_counts = _required_table_counts(verification)
        finally:
            verification.close()
        if backup_counts != source_counts:
            raise BackupError("Backup row counts do not match the source database")
        return backup_path
    except MigrationError:
        raise
    except sqlite3.Error as exc:
        raise BackupError(
            f"Could not create or verify SQLite backup: {backup_path}"
        ) from exc
    finally:
        if destination is not None:
            destination.close()
        source.close()


def _write_connection(path: Path) -> sqlite3.Connection:
    try:
        conn = sqlite3.connect(path)
    except sqlite3.Error as exc:
        raise DatabaseValidationError(f"Cannot open SQLite database: {path}") from exc
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
    except sqlite3.Error:
        conn.close()
        raise
    return conn


def _source_edge_exists(
    conn: sqlite3.Connection, sliced_id: str, gcode_id: str
) -> bool:
    return (
        conn.execute(
            """SELECT 1 FROM edges
               WHERE from_id = ? AND to_id = ? AND edge_type = ?
               LIMIT 1""",
            (sliced_id, gcode_id, _EXPORTED_TO),
        ).fetchone()
        is not None
    )


def _add_source_edge(conn: sqlite3.Connection, sliced_id: str, gcode_id: str) -> None:
    conn.execute(
        """INSERT INTO edges (id, from_id, to_id, edge_type, props)
           VALUES (?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), sliced_id, gcode_id, _EXPORTED_TO, "{}"),
    )


def _apply_record(conn: sqlite3.Connection, record: MigrationRecord) -> None:
    if record.classification is not Classification.added:
        return
    sliced_id = record.candidates[0].id
    if not _source_edge_exists(conn, sliced_id, record.gcode.id):
        _add_source_edge(conn, sliced_id, record.gcode.id)


def _apply_report(path: Path) -> MigrationReport:
    conn = _write_connection(path)
    try:
        _validate_connection(conn)
        conn.execute("BEGIN IMMEDIATE")
        report = _inventory_from_connection(conn)
        for record in report.records:
            _apply_record(conn, record)
        conn.commit()
        return report
    except (MigrationError, sqlite3.Error) as exc:
        conn.rollback()
        if isinstance(exc, MigrationError):
            raise
        raise MigrationError(
            "Migration transaction failed and was rolled back"
        ) from exc
    except Exception as exc:
        conn.rollback()
        raise MigrationError(
            "Migration transaction failed and was rolled back"
        ) from exc
    finally:
        conn.close()


def _acquire_lock(path: Path) -> Any:
    lock_path = Path(f"{path}.app.lock")
    handle = None
    try:
        handle = lock_path.open("a+")
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        if handle is not None:
            handle.close()
        raise LockContentionError(f"Migration lock is held: {lock_path}") from exc
    except OSError as exc:
        if handle is not None:
            handle.close()
        raise MigrationError(f"Cannot acquire migration lock: {lock_path}") from exc
    return handle


def migrate_print_execution_model(
    db_path: str | Path, *, apply: bool = False
) -> MigrationReport:
    """Inventory or backfill source edges without changing execution records.

    Dry runs use a SQLite read-only connection and create no lock, backup,
    journal, or database file. Apply obtains the shared API lock, creates a
    verified sibling backup, and inserts all proven source edges in one
    immediate transaction.
    """
    path = _resolved_path(db_path)
    if not apply:
        return inventory_migration(path)

    lock_handle = _acquire_lock(path)
    try:
        backup_path = _create_verified_backup(path)
        report = _apply_report(path)
        return MigrationReport(
            records=report.records, applied=True, backup_path=backup_path
        )
    finally:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)
        lock_handle.close()


def render_report(report: MigrationReport, *, as_json: bool = False) -> str:
    """Render a machine-readable JSON report or an operator-facing table."""
    if as_json:
        return json.dumps(report.as_dict(), indent=2, sort_keys=True)

    lines = [
        (
            f"{'GCodeFile':<26} {'Classification':<16} {'Candidates':<28} "
            f"{'Sources':<10} {'Prints':<10} {'Boards':<10}"
        ),
        "-" * 112,
    ]
    for record in report.records:
        candidates = ", ".join(candidate.id for candidate in record.candidates) or "-"
        lines.append(
            f"{f'{record.gcode.id} ({record.gcode.label})'[:26]:<26} "
            f"{record.classification.value:<16} {candidates[:28]:<28} "
            f"{','.join(record.source_edge_ids) or '-':<10} "
            f"{','.join(record.affected_print_ids) or '-':<10} "
            f"{','.join(record.affected_board_ids) or '-':<10}"
        )
        lines.append(f"  Action: {record.proposed_action}")
        lines.append(
            "  Evidence: "
            + ", ".join(
                f"{edge.id}:{edge.from_id}--{edge.edge_type}-->{edge.to_id}"
                for edge in record.evidence
            )
        )
    if not report.records:
        lines.append("No canonical GCode print or planned-board records found.")
    lines.append(
        f"\nSummary: {report.added_count} source edge(s) to add, "
        f"{len(report.findings)} finding(s)."
    )
    if report.applied:
        lines.append(f"Applied. Verified backup: {report.backup_path}")
    else:
        lines.append("Dry-run: no changes were made. Pass --yes to apply.")
    return "\n".join(lines)
