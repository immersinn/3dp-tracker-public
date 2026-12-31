"""Tests for the offline planned-board GCode provenance backfill."""

from __future__ import annotations

import fcntl
import json
import sqlite3
import sys
from collections.abc import Iterable
from pathlib import Path

import pytest

from lineage import cli, migration
from lineage.db import get_connection, init_db, upsert_node
from lineage.migration import (
    BackupError,
    Classification,
    DatabaseValidationError,
    LockContentionError,
    MigrationError,
    MigrationRecord,
    MigrationReport,
    inventory_migration,
    migrate_print_execution_model,
    render_report,
)
from lineage.models import NodeCreate, NodeType


@pytest.fixture
def migration_db(tmp_path: Path) -> Path:
    """Create the real lineage schema in an isolated database."""
    path = tmp_path / "lineage.db"
    conn = get_connection(path)
    init_db(conn)
    conn.close()
    return path


def _seed_nodes(db_path: Path, node_types: dict[str, NodeType]) -> dict[str, str]:
    conn = get_connection(db_path)
    try:
        return {
            name: upsert_node(
                conn,
                NodeCreate(type=node_type, label=f"{name} label"),
            ).id
            for name, node_type in node_types.items()
        }
    finally:
        conn.close()


def _seed_edge(
    db_path: Path,
    edge_id: str,
    from_id: str,
    to_id: str,
    edge_type: str,
    props: dict[str, object] | None = None,
) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """INSERT INTO edges (id, from_id, to_id, edge_type, props)
               VALUES (?, ?, ?, ?, ?)""",
            (
                edge_id,
                from_id,
                to_id,
                edge_type,
                json.dumps(props or {}, sort_keys=True),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _edge_rows(db_path: Path) -> frozenset[tuple[str, str, str, str, str]]:
    conn = get_connection(db_path)
    try:
        return frozenset(
            tuple(row)
            for row in conn.execute(
                """SELECT id, from_id, to_id, edge_type, props
                   FROM edges ORDER BY id"""
            )
        )
    finally:
        conn.close()


def _node_rows(db_path: Path) -> frozenset[tuple[str, str, str, str, str, str, str]]:
    conn = get_connection(db_path)
    try:
        return frozenset(
            tuple(row)
            for row in conn.execute(
                """SELECT id, type, label, meta, tags, created_at, updated_at
                   FROM nodes ORDER BY id"""
            )
        )
    finally:
        conn.close()


def _edge_count(db_path: Path, edge_type: str) -> int:
    conn = get_connection(db_path)
    try:
        return conn.execute(
            "SELECT COUNT(*) FROM edges WHERE edge_type = ?", (edge_type,)
        ).fetchone()[0]
    finally:
        conn.close()


def _counts(db_path: Path) -> tuple[int, int]:
    conn = get_connection(db_path)
    try:
        return (
            conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0],
        )
    finally:
        conn.close()


def _records_by_gcode(
    records: Iterable[MigrationRecord],
) -> dict[str, MigrationRecord]:
    return {record.gcode.id: record for record in records}


def _assert_lock_available(db_path: Path) -> None:
    lock_path = Path(f"{db_path}.app.lock")
    with lock_path.open("a+") as lock_handle:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)


def _seed_authoritative_chain(
    db_path: Path, *, prefix: str = "", printed: bool = True
) -> tuple[dict[str, str], dict[str, str]]:
    nodes = _seed_nodes(
        db_path,
        {
            f"{prefix}part": NodeType.build_part,
            f"{prefix}sliced": NodeType.sliced_file,
            f"{prefix}board": NodeType.planned_board,
            f"{prefix}gcode": NodeType.gcode_file,
            f"{prefix}print": NodeType.print_,
        },
    )
    edges = {
        "reference": f"{prefix}reference",
        "required": f"{prefix}required",
        "target": f"{prefix}target",
        "printed": f"{prefix}printed",
    }
    _seed_edge(
        db_path,
        edges["reference"],
        nodes[f"{prefix}part"],
        nodes[f"{prefix}sliced"],
        "REFERENCES",
    )
    _seed_edge(
        db_path,
        edges["required"],
        nodes[f"{prefix}part"],
        nodes[f"{prefix}board"],
        "REQUIRES_BOARD",
        {"sequence": 1},
    )
    _seed_edge(
        db_path,
        edges["target"],
        nodes[f"{prefix}board"],
        nodes[f"{prefix}gcode"],
        "TARGETS",
    )
    if printed:
        _seed_edge(
            db_path,
            edges["printed"],
            nodes[f"{prefix}gcode"],
            nodes[f"{prefix}print"],
            "PRINTED_AS",
            {"attempt": 1},
        )
    return nodes, edges


def test_inventory_rejects_missing_and_incomplete_databases(tmp_path: Path) -> None:
    missing = tmp_path / "missing.db"
    incomplete = tmp_path / "incomplete.db"
    sqlite3.connect(incomplete).close()

    with pytest.raises(
        DatabaseValidationError, match="does not exist or is not a file"
    ):
        inventory_migration(missing)
    with pytest.raises(
        DatabaseValidationError, match="Missing required database table"
    ):
        inventory_migration(incomplete)


def test_inventory_reports_authoritative_evidence_and_addition(
    migration_db: Path,
) -> None:
    nodes, edge_ids = _seed_authoritative_chain(migration_db)

    report = inventory_migration(migration_db)

    assert isinstance(report, MigrationReport)
    assert report.applied is False
    assert report.backup_path is None
    assert report.added_count == report.converted_count == 1
    assert report.findings == ()
    assert report.exit_code == 0
    record = report.records[0]
    assert record.classification is Classification.added
    assert [candidate.id for candidate in record.candidates] == [nodes["sliced"]]
    assert record.source_edge_ids == ()
    assert record.printed_as_edge_ids == (edge_ids["printed"],)
    assert record.targets_edge_ids == (edge_ids["target"],)
    assert record.requires_board_edge_ids == (edge_ids["required"],)
    assert record.references_edge_ids == (edge_ids["reference"],)
    assert record.affected_print_ids == (nodes["print"],)
    assert record.affected_board_ids == (nodes["board"],)
    assert {edge.id for edge in record.evidence} == set(edge_ids.values())

    payload = json.loads(render_report(report, as_json=True))
    assert payload == report.as_dict()
    assert payload["summary"] == {"total": 1, "added": 1, "findings": 0}
    assert "SlicedFile--EXPORTED_TO-->GCodeFile" in render_report(report)


def test_render_report_handles_an_empty_inventory(migration_db: Path) -> None:
    report = inventory_migration(migration_db)

    assert report.records == ()
    rendered = render_report(report)
    assert "No canonical GCode print or planned-board records found." in rendered
    assert "Summary: 0 source edge(s) to add, 0 finding(s)." in rendered


def test_dry_run_json_does_not_create_a_lock_backup_or_database_write(
    migration_db: Path, monkeypatch, capsys
) -> None:
    nodes = _seed_nodes(
        migration_db,
        {"gcode": NodeType.gcode_file, "print": NodeType.print_},
    )
    _seed_edge(migration_db, "printed", nodes["gcode"], nodes["print"], "PRINTED_AS")
    before_edges = _edge_rows(migration_db)
    before_nodes = _node_rows(migration_db)

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "lineage",
            "migrate-print-execution-model",
            "--db",
            str(migration_db),
            "--json",
        ],
    )
    with pytest.raises(SystemExit) as exit_info:
        cli.main()

    assert exit_info.value.code == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"] == {"total": 1, "added": 0, "findings": 1}
    assert payload["records"][0]["classification"] == "unresolved"
    assert _edge_rows(migration_db) == before_edges
    assert _node_rows(migration_db) == before_nodes
    assert list(migration_db.parent.glob(f"{migration_db.name}.backup-*")) == []
    assert not Path(f"{migration_db}.app.lock").exists()


def test_apply_adds_only_the_proven_source_edge_and_creates_backup(
    migration_db: Path,
) -> None:
    nodes, _ = _seed_authoritative_chain(migration_db)
    before_edges = _edge_rows(migration_db)
    before_nodes = _node_rows(migration_db)

    report = migrate_print_execution_model(migration_db, apply=True)

    assert report.applied is True
    assert report.backup_path is not None
    assert _edge_rows(report.backup_path) == before_edges
    assert _node_rows(report.backup_path) == before_nodes
    assert _node_rows(migration_db) == before_nodes
    added = _edge_rows(migration_db) - before_edges
    assert len(added) == 1
    (_, from_id, to_id, edge_type, props) = next(iter(added))
    assert (from_id, to_id, edge_type, props) == (
        nodes["sliced"],
        nodes["gcode"],
        "EXPORTED_TO",
        "{}",
    )
    assert report.added_count == 1
    assert report.findings == ()


def test_shared_gcode_across_boards_adds_one_deduplicated_source_edge(
    migration_db: Path,
) -> None:
    nodes, _ = _seed_authoritative_chain(migration_db, printed=False)
    board_two = _seed_nodes(migration_db, {"board-two": NodeType.planned_board})[
        "board-two"
    ]
    _seed_edge(
        migration_db,
        "required-two",
        nodes["part"],
        board_two,
        "REQUIRES_BOARD",
        {"sequence": 2},
    )
    _seed_edge(migration_db, "target-two", board_two, nodes["gcode"], "TARGETS")

    report = migrate_print_execution_model(migration_db, apply=True)
    record = report.records[0]

    assert record.classification is Classification.added
    assert record.affected_board_ids == tuple(sorted((nodes["board"], board_two)))
    assert record.targets_edge_ids == ("target", "target-two")
    assert record.requires_board_edge_ids == ("required", "required-two")
    assert _edge_count(migration_db, "EXPORTED_TO") == 1
    assert _edge_count(migration_db, "TARGETS") == 2


def test_ambiguous_candidates_are_auditable_and_unchanged(migration_db: Path) -> None:
    first, _ = _seed_authoritative_chain(migration_db, prefix="one-", printed=False)
    second, _ = _seed_authoritative_chain(migration_db, prefix="two-", printed=False)
    _seed_edge(
        migration_db,
        "shared-target",
        second["two-board"],
        first["one-gcode"],
        "TARGETS",
    )
    before_edges = _edge_rows(migration_db)

    report = migrate_print_execution_model(migration_db, apply=True)
    record = _records_by_gcode(report.records)[first["one-gcode"]]

    assert record.classification is Classification.ambiguous
    assert {candidate.id for candidate in record.candidates} == {
        first["one-sliced"],
        second["two-sliced"],
    }
    assert report.exit_code == 2
    after_edges = _edge_rows(migration_db)
    assert before_edges <= after_edges
    assert not any(
        edge[2] == first["one-gcode"] and edge[3] == "EXPORTED_TO"
        for edge in after_edges
    )


def test_print_only_gcode_without_candidate_remains_unchanged(
    migration_db: Path,
) -> None:
    nodes = _seed_nodes(
        migration_db,
        {"gcode": NodeType.gcode_file, "print": NodeType.print_},
    )
    _seed_edge(migration_db, "printed", nodes["gcode"], nodes["print"], "PRINTED_AS")
    before_edges = _edge_rows(migration_db)

    report = migrate_print_execution_model(migration_db, apply=True)

    record = report.records[0]
    assert record.classification is Classification.unresolved
    assert record.affected_print_ids == (nodes["print"],)
    assert _edge_rows(migration_db) == before_edges
    assert report.exit_code == 2


def test_existing_different_source_is_auditable_conflict_and_is_unchanged(
    migration_db: Path,
) -> None:
    nodes, _ = _seed_authoritative_chain(migration_db)
    other_sliced = _seed_nodes(migration_db, {"other": NodeType.sliced_file})["other"]
    _seed_edge(
        migration_db,
        "conflicting-source",
        other_sliced,
        nodes["gcode"],
        "EXPORTED_TO",
    )
    before_edges = _edge_rows(migration_db)
    before_nodes = _node_rows(migration_db)

    report = migrate_print_execution_model(migration_db, apply=True)
    record = report.records[0]

    assert record.classification is Classification.conflict
    assert record.source_edge_ids == ("conflicting-source",)
    assert report.findings == (record,)
    assert report.exit_code == 2
    payload = json.loads(render_report(report, as_json=True))
    assert payload["records"][0]["classification"] == "conflict"
    assert payload["records"][0]["edge_ids"]["source"] == ["conflicting-source"]
    assert _edge_rows(migration_db) == before_edges
    assert _node_rows(migration_db) == before_nodes
    assert _edge_count(migration_db, "EXPORTED_TO") == 1


def test_existing_matching_source_is_idempotent(migration_db: Path) -> None:
    nodes, _ = _seed_authoritative_chain(migration_db)

    first = migrate_print_execution_model(migration_db, apply=True)
    after_first = _edge_rows(migration_db)
    second = migrate_print_execution_model(migration_db, apply=True)

    assert first.records[0].classification is Classification.added
    assert second.records[0].classification is Classification.already_linked
    assert second.added_count == 0
    assert second.findings == ()
    assert _edge_rows(migration_db) == after_first
    assert _edge_count(migration_db, "EXPORTED_TO") == 1


def test_duplicate_matching_sources_are_auditable_conflicts_and_unchanged(
    migration_db: Path,
) -> None:
    nodes, _ = _seed_authoritative_chain(migration_db)
    _seed_edge(
        migration_db,
        "matching-source-one",
        nodes["sliced"],
        nodes["gcode"],
        "EXPORTED_TO",
    )
    _seed_edge(
        migration_db,
        "matching-source-two",
        nodes["sliced"],
        nodes["gcode"],
        "EXPORTED_TO",
    )
    before_edges = _edge_rows(migration_db)
    before_nodes = _node_rows(migration_db)

    report = migrate_print_execution_model(migration_db, apply=True)
    record = report.records[0]

    assert record.classification is Classification.conflict
    assert record.source_edge_ids == (
        "matching-source-one",
        "matching-source-two",
    )
    assert report.findings == (record,)
    assert report.exit_code == 2
    assert _edge_rows(migration_db) == before_edges
    assert _node_rows(migration_db) == before_nodes
    assert _edge_count(migration_db, "EXPORTED_TO") == 2


def test_apply_rolls_back_all_source_additions_on_insert_failure(
    migration_db: Path,
) -> None:
    _seed_authoritative_chain(migration_db)
    before_edges = _edge_rows(migration_db)
    before_nodes = _node_rows(migration_db)
    conn = get_connection(migration_db)
    try:
        conn.executescript(
            """
            CREATE TRIGGER abort_source_insert
            BEFORE INSERT ON edges
            WHEN NEW.edge_type = 'EXPORTED_TO'
            BEGIN
              SELECT RAISE(ABORT, 'injected source insert failure');
            END;
            """
        )
        conn.commit()
    finally:
        conn.close()

    with pytest.raises(MigrationError, match="rolled back"):
        migrate_print_execution_model(migration_db, apply=True)

    assert _edge_rows(migration_db) == before_edges
    assert _node_rows(migration_db) == before_nodes
    backups = [
        backup
        for backup in migration_db.parent.glob(f"{migration_db.name}.backup-*")
        if not backup.name.endswith(("-wal", "-shm"))
    ]
    assert len(backups) == 1
    assert _edge_rows(backups[0]) == before_edges
    _assert_lock_available(migration_db)


def test_apply_preserves_database_when_backup_fails(
    migration_db: Path, tmp_path: Path, monkeypatch
) -> None:
    _seed_authoritative_chain(migration_db)
    before_edges = _edge_rows(migration_db)
    backup_directory = tmp_path / "backup-directory"
    backup_directory.mkdir()
    monkeypatch.setattr(migration, "_backup_filename", lambda _: backup_directory)

    with pytest.raises(BackupError, match="Could not create or verify SQLite backup"):
        migrate_print_execution_model(migration_db, apply=True)

    assert _edge_rows(migration_db) == before_edges
    _assert_lock_available(migration_db)


def test_apply_releases_lock_after_write_connection_failure(
    migration_db: Path, monkeypatch
) -> None:
    _seed_authoritative_chain(migration_db)
    original_connect = sqlite3.connect

    def fail_primary_write(
        database: str | Path, *args: object, **kwargs: object
    ) -> sqlite3.Connection:
        if database == migration_db:
            raise sqlite3.OperationalError("injected write connection failure")
        return original_connect(database, *args, **kwargs)

    monkeypatch.setattr(migration.sqlite3, "connect", fail_primary_write)
    with pytest.raises(DatabaseValidationError, match="Cannot open SQLite database"):
        migrate_print_execution_model(migration_db, apply=True)

    _assert_lock_available(migration_db)


def test_cli_reports_lock_contention_before_backup_or_mutation(
    migration_db: Path, monkeypatch, capsys
) -> None:
    _seed_authoritative_chain(migration_db)
    before_edges = _edge_rows(migration_db)
    lock_path = Path(f"{migration_db}.app.lock")

    with lock_path.open("a+") as lock_handle:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "lineage",
                "migrate-print-execution-model",
                "--db",
                str(migration_db),
                "--yes",
            ],
        )
        with pytest.raises(SystemExit) as exit_info:
            cli.main()
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)

    assert exit_info.value.code == 3
    assert "Migration lock is held" in capsys.readouterr().err
    assert _edge_rows(migration_db) == before_edges
    assert list(migration_db.parent.glob(f"{migration_db.name}.backup-*")) == []
    with pytest.raises(LockContentionError):
        with lock_path.open("a+") as lock_handle:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            migrate_print_execution_model(migration_db, apply=True)


def test_hdry_rehearsal_adds_only_expected_deduplicated_source_edges(
    migration_db: Path,
) -> None:
    node_types: dict[str, NodeType] = {}
    node_types.update({f"part-{index}": NodeType.build_part for index in range(7)})
    node_types.update({f"sliced-{index}": NodeType.sliced_file for index in range(7)})
    node_types.update({f"board-{index}": NodeType.planned_board for index in range(63)})
    node_types.update({f"gcode-{index}": NodeType.gcode_file for index in range(53)})
    node_types.update(
        {f"print-only-gcode-{index}": NodeType.gcode_file for index in range(24)}
    )
    node_types.update({f"print-{index}": NodeType.print_ for index in range(59)})
    node_types.update({f"doc-{index}": NodeType.doc_file for index in range(18)})
    nodes = _seed_nodes(migration_db, node_types)

    for part_index in range(7):
        _seed_edge(
            migration_db,
            f"reference-{part_index}",
            nodes[f"part-{part_index}"],
            nodes[f"sliced-{part_index}"],
            "REFERENCES",
        )
    gcode_offset = 0
    board_index = 0
    for part_index, unique_gcodes in enumerate((8, 8, 8, 8, 7, 7, 7)):
        gcode_indices = list(range(gcode_offset, gcode_offset + unique_gcodes))
        gcode_offset += unique_gcodes
        for sequence in range(1, 10):
            gcode_index = gcode_indices[(sequence - 1) % unique_gcodes]
            _seed_edge(
                migration_db,
                f"required-{board_index}",
                nodes[f"part-{part_index}"],
                nodes[f"board-{board_index}"],
                "REQUIRES_BOARD",
                {"sequence": sequence},
            )
            _seed_edge(
                migration_db,
                f"target-{board_index}",
                nodes[f"board-{board_index}"],
                nodes[f"gcode-{gcode_index}"],
                "TARGETS",
            )
            board_index += 1
    for print_index in range(59):
        gcode_name = (
            f"gcode-{print_index}"
            if print_index < 35
            else f"print-only-gcode-{print_index - 35}"
        )
        _seed_edge(
            migration_db,
            f"printed-{print_index}",
            nodes[gcode_name],
            nodes[f"print-{print_index}"],
            "PRINTED_AS",
        )
    for unrelated_index in range(164):
        _seed_edge(
            migration_db,
            f"unrelated-{unrelated_index}",
            nodes[f"doc-{unrelated_index % 18}"],
            nodes[f"part-{unrelated_index % 7}"],
            "DOCUMENTED_BY",
        )

    assert _counts(migration_db) == (231, 356)
    assert _edge_count(migration_db, "REFERENCES") == 7
    assert _edge_count(migration_db, "REQUIRES_BOARD") == 63
    assert _edge_count(migration_db, "TARGETS") == 63
    assert _edge_count(migration_db, "PRINTED_AS") == 59

    report = migrate_print_execution_model(migration_db, apply=True)

    assert report.added_count == 53
    assert len(report.findings) == 24
    assert _counts(migration_db) == (231, 409)
    assert _edge_count(migration_db, "EXPORTED_TO") == 53
    assert _edge_count(migration_db, "REFERENCES") == 7
    assert _edge_count(migration_db, "REQUIRES_BOARD") == 63
    assert _edge_count(migration_db, "TARGETS") == 63
    assert _edge_count(migration_db, "PRINTED_AS") == 59
    records = _records_by_gcode(report.records)
    assert (
        sum(
            record.classification is Classification.unresolved
            for record in records.values()
        )
        == 24
    )
