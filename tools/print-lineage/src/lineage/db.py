"""SQLite persistence layer: nodes, edges, FTS5."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .models import (
    Edge,
    EdgeCreate,
    EdgeType,
    Node,
    NodeCreate,
    NodeType,
    NodeUpdate,
    PrintMeta,
)

_ISO = "%Y-%m-%dT%H:%M:%S.%f"


class PlannedBoardSourceSelectionError(ValueError):
    """Raised when a board's selected master is not an eligible part reference."""


class PrintExecutionUpdateError(ValueError):
    """Base exception for an atomic Print execution update."""

    status_code = 409


class PrintExecutionUpdateNotFoundError(PrintExecutionUpdateError):
    """Raised when the Print addressed by an execution update does not exist."""

    status_code = 404


class PrintExecutionUpdateValidationError(PrintExecutionUpdateError):
    """Raised when an execution-update payload identifies invalid data."""

    status_code = 422


def _now() -> str:
    return datetime.now(UTC).strftime(_ISO)


def _path_hash(path: str) -> str:
    return hashlib.sha256(path.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

_DDL = """
CREATE TABLE IF NOT EXISTS nodes (
    id          TEXT PRIMARY KEY,
    type        TEXT NOT NULL,
    label       TEXT NOT NULL,
    meta        TEXT NOT NULL DEFAULT '{}',
    tags        TEXT NOT NULL DEFAULT '',
    path        TEXT,
    path_hash   TEXT,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS edges (
    id          TEXT PRIMARY KEY,
    from_id     TEXT NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    to_id       TEXT NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    edge_type   TEXT NOT NULL,
    props       TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_nodes_type     ON nodes(type);
CREATE INDEX IF NOT EXISTS idx_nodes_path_hash ON nodes(path_hash);
CREATE INDEX IF NOT EXISTS idx_edges_from     ON edges(from_id);
CREATE INDEX IF NOT EXISTS idx_edges_to       ON edges(to_id);

CREATE VIRTUAL TABLE IF NOT EXISTS nodes_fts USING fts5(
    id UNINDEXED,
    label,
    tags,
    content='nodes',
    content_rowid='rowid'
);

CREATE TRIGGER IF NOT EXISTS nodes_ai AFTER INSERT ON nodes BEGIN
    INSERT INTO nodes_fts(rowid, id, label, tags)
    VALUES (new.rowid, new.id, new.label, new.tags);
END;

CREATE TRIGGER IF NOT EXISTS nodes_au AFTER UPDATE ON nodes BEGIN
    INSERT INTO nodes_fts(nodes_fts, rowid, id, label, tags)
    VALUES ('delete', old.rowid, old.id, old.label, old.tags);
    INSERT INTO nodes_fts(rowid, id, label, tags)
    VALUES (new.rowid, new.id, new.label, new.tags);
END;

CREATE TRIGGER IF NOT EXISTS nodes_ad AFTER DELETE ON nodes BEGIN
    INSERT INTO nodes_fts(nodes_fts, rowid, id, label, tags)
    VALUES ('delete', old.rowid, old.id, old.label, old.tags);
END;
"""


# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(_DDL)
    conn.commit()


# ---------------------------------------------------------------------------
# Node helpers
# ---------------------------------------------------------------------------


def _row_to_node(row: sqlite3.Row) -> Node:
    return Node(
        id=row["id"],
        type=NodeType(row["type"]),
        label=row["label"],
        meta=json.loads(row["meta"]),
        tags=row["tags"].split() if row["tags"] else [],
        path=row["path"],
        path_hash=row["path_hash"],
        created_at=datetime.strptime(row["created_at"], _ISO).replace(tzinfo=UTC),
        updated_at=datetime.strptime(row["updated_at"], _ISO).replace(tzinfo=UTC),
    )


def upsert_node(conn: sqlite3.Connection, create: NodeCreate) -> Node:
    """Insert or update a node; deduplicates by path_hash when path is set."""
    import uuid

    ph = _path_hash(create.path) if create.path else None
    now = _now()

    if ph:
        row = conn.execute("SELECT id FROM nodes WHERE path_hash = ?", (ph,)).fetchone()
        if row:
            node_id = row["id"]
            conn.execute(
                """UPDATE nodes SET label=?, meta=?, tags=?, path=?, updated_at=?
                   WHERE id=?""",
                (
                    create.label,
                    json.dumps(create.meta),
                    " ".join(create.tags),
                    create.path,
                    now,
                    node_id,
                ),
            )
            conn.commit()
            return get_node(conn, node_id)

    node_id = str(uuid.uuid4())
    conn.execute(
        """INSERT INTO nodes (id, type, label, meta, tags, path, path_hash,
           created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            node_id,
            create.type.value,
            create.label,
            json.dumps(create.meta),
            " ".join(create.tags),
            create.path,
            ph,
            now,
            now,
        ),
    )
    conn.commit()
    return get_node(conn, node_id)


def get_node(conn: sqlite3.Connection, node_id: str) -> Node:
    row = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
    if row is None:
        raise KeyError(f"Node not found: {node_id}")
    return _row_to_node(row)


def list_nodes(
    conn: sqlite3.Connection,
    node_type: NodeType | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[Node]:
    if node_type:
        rows = conn.execute(
            "SELECT * FROM nodes WHERE type = ? LIMIT ? OFFSET ?",
            (node_type.value, limit, offset),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM nodes LIMIT ? OFFSET ?", (limit, offset)
        ).fetchall()
    return [_row_to_node(r) for r in rows]


def list_tags(conn: sqlite3.Connection) -> list[str]:
    tags: set[str] = set()
    for row in conn.execute("SELECT tags FROM nodes"):
        tags.update(row["tags"].split())
    return sorted(tags)


def update_node(conn: sqlite3.Connection, node_id: str, upd: NodeUpdate) -> Node:
    existing = get_node(conn, node_id)
    label = upd.label if upd.label is not None else existing.label
    meta = upd.meta if upd.meta is not None else existing.meta
    tags = upd.tags if upd.tags is not None else existing.tags
    path = upd.path if upd.path is not None else existing.path
    ph = _path_hash(path) if path else existing.path_hash
    conn.execute(
        """UPDATE nodes SET label=?, meta=?, tags=?, path=?, path_hash=?,
           updated_at=? WHERE id=?""",
        (label, json.dumps(meta), " ".join(tags), path, ph, _now(), node_id),
    )
    conn.commit()
    return get_node(conn, node_id)


def delete_node(conn: sqlite3.Connection, node_id: str) -> None:
    conn.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
    conn.commit()


# ---------------------------------------------------------------------------
# Edge helpers
# ---------------------------------------------------------------------------


def _row_to_edge(row: sqlite3.Row) -> Edge:
    return Edge(
        id=row["id"],
        from_id=row["from_id"],
        to_id=row["to_id"],
        edge_type=EdgeType(row["edge_type"]),
        props=json.loads(row["props"]),
    )


def add_edge(conn: sqlite3.Connection, create: EdgeCreate) -> Edge:
    import uuid

    edge_id = str(uuid.uuid4())
    conn.execute(
        """INSERT INTO edges (id, from_id, to_id, edge_type, props)
           VALUES (?, ?, ?, ?, ?)""",
        (
            edge_id,
            create.from_id,
            create.to_id,
            create.edge_type.value,
            json.dumps(create.props),
        ),
    )
    conn.commit()
    return get_edge(conn, edge_id)


def get_edge(conn: sqlite3.Connection, edge_id: str) -> Edge:
    row = conn.execute("SELECT * FROM edges WHERE id = ?", (edge_id,)).fetchone()
    if row is None:
        raise KeyError(f"Edge not found: {edge_id}")
    return _row_to_edge(row)


def get_edges(
    conn: sqlite3.Connection,
    from_id: str | None = None,
    to_id: str | None = None,
    edge_type: EdgeType | None = None,
) -> list[Edge]:
    clauses: list[str] = []
    params: list[Any] = []
    if from_id:
        clauses.append("from_id = ?")
        params.append(from_id)
    if to_id:
        clauses.append("to_id = ?")
        params.append(to_id)
    if edge_type:
        clauses.append("edge_type = ?")
        params.append(edge_type.value)
    where = "WHERE " + " AND ".join(clauses) if clauses else ""
    rows = conn.execute(f"SELECT * FROM edges {where}", params).fetchall()  # noqa: S608  # nosec B608
    return [_row_to_edge(r) for r in rows]


def delete_edge(conn: sqlite3.Connection, edge_id: str) -> None:
    conn.execute("DELETE FROM edges WHERE id = ?", (edge_id,))
    conn.commit()


def update_print_execution(
    conn: sqlite3.Connection,
    print_id: str,
    gcode_file_id: str,
    meta: dict[str, Any],
    label: str | None = None,
    tags: list[str] | None = None,
) -> tuple[Node, Edge, str | None]:
    """Atomically set a Print's execution GCode and merge its metadata.

    The write lock is acquired before every node, edge, metadata, and plan
    invariant is read. A Print can have zero or one PRINTED_AS edge before
    this operation; more than one (or one from a non-GCodeFile) is corrupt.
    When the GCode does not change, its existing edge is retained verbatim.
    """
    import uuid

    with conn:
        conn.execute("BEGIN IMMEDIATE")
        print_row = conn.execute(
            "SELECT * FROM nodes WHERE id = ?", (print_id,)
        ).fetchone()
        if print_row is None:
            raise PrintExecutionUpdateNotFoundError("Print not found")
        print_node = _row_to_node(print_row)
        if print_node.type != NodeType.print_:
            raise PrintExecutionUpdateNotFoundError("Not a Print node")

        gcode_row = conn.execute(
            "SELECT type FROM nodes WHERE id = ?", (gcode_file_id,)
        ).fetchone()
        if gcode_row is None or gcode_row["type"] != NodeType.gcode_file.value:
            raise PrintExecutionUpdateValidationError(
                f"Expected GCodeFile node: {gcode_file_id}"
            )

        execution_rows = conn.execute(
            """SELECT e.*, source.type AS source_type
               FROM edges e JOIN nodes source ON source.id = e.from_id
               WHERE e.to_id = ? AND e.edge_type = ?""",
            (print_id, EdgeType.printed_as.value),
        ).fetchall()
        if len(execution_rows) > 1:
            raise PrintExecutionUpdateError("Ambiguous Print PRINTED_AS relationship")
        old_execution_row = execution_rows[0] if execution_rows else None
        if (
            old_execution_row is not None
            and old_execution_row["source_type"] != NodeType.gcode_file.value
        ):
            raise PrintExecutionUpdateError(
                "Print PRINTED_AS source is not a GCodeFile"
            )

        try:
            final_meta = PrintMeta.model_validate(
                {**print_node.meta, **meta}
            ).model_dump()
        except ValidationError as exc:
            raise PrintExecutionUpdateValidationError("Invalid Print metadata") from exc

        if final_meta["result"] == "success":
            plan_rows = conn.execute(
                """SELECT e.*, board.type AS board_type
                   FROM edges e JOIN nodes board ON board.id = e.to_id
                   WHERE e.from_id = ? AND e.edge_type = ?""",
                (print_id, EdgeType.satisfies_plan.value),
            ).fetchall()
            if len(plan_rows) > 1:
                raise PrintExecutionUpdateError(
                    "Ambiguous Print SATISFIES_PLAN relationship"
                )
            if plan_rows:
                plan_row = plan_rows[0]
                if plan_row["board_type"] != NodeType.planned_board.value:
                    raise PrintExecutionUpdateError(
                        "Print SATISFIES_PLAN target is not a PlannedBoard"
                    )
                target_rows = conn.execute(
                    """SELECT e.*, target.type AS target_type
                       FROM edges e JOIN nodes target ON target.id = e.to_id
                       WHERE e.from_id = ? AND e.edge_type = ?""",
                    (plan_row["to_id"], EdgeType.targets.value),
                ).fetchall()
                if not target_rows:
                    raise PrintExecutionUpdateError(
                        "PlannedBoard has no target GCodeFile"
                    )
                if len(target_rows) > 1:
                    raise PrintExecutionUpdateError(
                        "Ambiguous PlannedBoard TARGETS relationship"
                    )
                target_row = target_rows[0]
                if target_row["target_type"] != NodeType.gcode_file.value:
                    raise PrintExecutionUpdateError(
                        "PlannedBoard TARGETS target is not a GCodeFile"
                    )
                if target_row["to_id"] != gcode_file_id:
                    raise PrintExecutionUpdateError(
                        "Print GCodeFile does not match PlannedBoard target"
                    )

        now = _now()
        conn.execute(
            """UPDATE nodes SET label = ?, meta = ?, tags = ?, updated_at = ?
               WHERE id = ?""",
            (
                label if label is not None else print_node.label,
                json.dumps(final_meta),
                " ".join(tags if tags is not None else print_node.tags),
                now,
                print_id,
            ),
        )

        replaced_edge_id: str | None = None
        if old_execution_row is None:
            execution_edge_id = str(uuid.uuid4())
            conn.execute(
                """INSERT INTO edges (id, from_id, to_id, edge_type, props)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    execution_edge_id,
                    gcode_file_id,
                    print_id,
                    EdgeType.printed_as.value,
                    "{}",
                ),
            )
        elif old_execution_row["from_id"] == gcode_file_id:
            execution_edge_id = old_execution_row["id"]
        else:
            replaced_edge_id = old_execution_row["id"]
            execution_edge_id = str(uuid.uuid4())
            conn.execute("DELETE FROM edges WHERE id = ?", (replaced_edge_id,))
            conn.execute(
                """INSERT INTO edges (id, from_id, to_id, edge_type, props)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    execution_edge_id,
                    gcode_file_id,
                    print_id,
                    EdgeType.printed_as.value,
                    "{}",
                ),
            )
        # Materialize response rows before releasing the SQLite write lock.
        updated_print = get_node(conn, print_id)
        execution_edge = get_edge(conn, execution_edge_id)
    return updated_print, execution_edge, replaced_edge_id


def swap_planned_board_sequences(
    conn: sqlite3.Connection,
    part_id: str,
    board_id: str,
    adjacent_board_id: str,
) -> list[Edge]:
    """Atomically swap the sequence values of two boards owned by one part."""
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        edges = get_edges(conn, from_id=part_id, edge_type=EdgeType.requires_board)
        board_ids = [edge.to_id for edge in edges]
        if len(board_ids) != len(set(board_ids)):
            raise ValueError("BuildPart has ambiguous PlannedBoard ownership edges")
        sequences = [edge.props.get("sequence") for edge in edges]
        if any(
            isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1
            for sequence in sequences
        ):
            raise ValueError("Planned board sequences must be positive integers")
        if len(sequences) != len(set(sequences)):
            raise ValueError("Planned board sequences must be unique")

        matching = {
            candidate_id: [edge for edge in edges if edge.to_id == candidate_id]
            for candidate_id in (board_id, adjacent_board_id)
        }
        if any(len(candidate_edges) != 1 for candidate_edges in matching.values()):
            raise KeyError("Both planned boards must belong once to the build part")

        board_edge = matching[board_id][0]
        adjacent_edge = matching[adjacent_board_id][0]
        board_sequence = board_edge.props["sequence"]
        adjacent_sequence = adjacent_edge.props["sequence"]

        board_props = {**board_edge.props, "sequence": adjacent_sequence}
        adjacent_props = {**adjacent_edge.props, "sequence": board_sequence}
        conn.execute(
            "UPDATE edges SET props = ? WHERE id = ?",
            (json.dumps(board_props), board_edge.id),
        )
        conn.execute(
            "UPDATE edges SET props = ? WHERE id = ?",
            (json.dumps(adjacent_props), adjacent_edge.id),
        )
    return [get_edge(conn, board_edge.id), get_edge(conn, adjacent_edge.id)]


def create_build_part_with_owner(
    conn: sqlite3.Connection, part: NodeCreate, project_id: str
) -> tuple[Node, Edge]:
    """Atomically insert a BuildPart node and its REALIZED_BY ownership edge.

    Both rows are written in a single transaction so a failure creating the
    edge (e.g. `project_id` does not reference an existing node, which
    raises a foreign-key IntegrityError) rolls back the node insert too,
    leaving no orphaned BuildPart behind.
    """
    import uuid

    node_id = str(uuid.uuid4())
    edge_id = str(uuid.uuid4())
    now = _now()
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """INSERT INTO nodes (id, type, label, meta, tags, path, path_hash,
               created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                node_id,
                NodeType.build_part.value,
                part.label,
                json.dumps(part.meta),
                " ".join(part.tags),
                None,
                None,
                now,
                now,
            ),
        )
        conn.execute(
            """INSERT INTO edges (id, from_id, to_id, edge_type, props)
               VALUES (?, ?, ?, ?, ?)""",
            (edge_id, node_id, project_id, EdgeType.realized_by.value, "{}"),
        )
    return get_node(conn, node_id), get_edge(conn, edge_id)


def create_planned_board_with_edges(
    conn: sqlite3.Connection,
    board: NodeCreate,
    part_id: str,
    sequence: int,
    target_gcode_file_id: str,
    source_sliced_file_id: str | None,
) -> tuple[Node, Edge, Edge, Edge]:
    """Atomically insert a PlannedBoard node, its REQUIRES_BOARD ownership
    edge (carrying the validated positive `sequence`), its TARGETS edge to a
    GCodeFile, and the source SlicedFile's EXPORTED_TO edge.

    Source selection is revalidated after acquiring the write lock: an omitted
    source selects the sole referenced SlicedFile, while an explicit source
    must still be a BuildPart reference. The source edge is reused when it
    already identifies that master. A different existing source for the
    GCodeFile is rejected. All writes are in one transaction so a failed
    source or target association leaves no partially-created board.
    """
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
        raise ValueError("sequence must be a positive integer")

    import uuid

    node_id = str(uuid.uuid4())
    requires_edge_id = str(uuid.uuid4())
    targets_edge_id = str(uuid.uuid4())
    exported_edge_id = str(uuid.uuid4())
    now = _now()
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        reference_rows = conn.execute(
            """SELECT DISTINCT e.to_id
               FROM edges e JOIN nodes n ON n.id = e.to_id
               WHERE e.from_id = ? AND e.edge_type = ? AND n.type = ?""",
            (
                part_id,
                EdgeType.references.value,
                NodeType.sliced_file.value,
            ),
        ).fetchall()
        reference_ids = {row["to_id"] for row in reference_rows}
        if not reference_ids:
            raise PlannedBoardSourceSelectionError(
                "BuildPart must reference a SlicedFile master before creating a "
                "PlannedBoard"
            )
        if source_sliced_file_id is None:
            if len(reference_ids) != 1:
                raise PlannedBoardSourceSelectionError(
                    "BuildPart references multiple SlicedFile masters; specify "
                    "source_sliced_file_id"
                )
            source_sliced_file_id = next(iter(reference_ids))
        elif source_sliced_file_id not in reference_ids:
            raise PlannedBoardSourceSelectionError(
                "source_sliced_file_id must identify a SlicedFile master referenced "
                "by the BuildPart"
            )
        if any(
            edge.props.get("sequence") == sequence
            for edge in get_edges(
                conn, from_id=part_id, edge_type=EdgeType.requires_board
            )
        ):
            raise ValueError("sequence already exists for this BuildPart")
        source_rows = conn.execute(
            """SELECT * FROM edges
               WHERE to_id = ? AND edge_type = ?""",
            (target_gcode_file_id, EdgeType.exported_to.value),
        ).fetchall()
        conflicting_source = next(
            (row for row in source_rows if row["from_id"] != source_sliced_file_id),
            None,
        )
        if conflicting_source is not None:
            raise ValueError("GCodeFile already has a different SlicedFile source")
        source_row = next(
            (row for row in source_rows if row["from_id"] == source_sliced_file_id),
            None,
        )
        conn.execute(
            """INSERT INTO nodes (id, type, label, meta, tags, path, path_hash,
               created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                node_id,
                NodeType.planned_board.value,
                board.label,
                json.dumps(board.meta),
                " ".join(board.tags),
                None,
                None,
                now,
                now,
            ),
        )
        conn.execute(
            """INSERT INTO edges (id, from_id, to_id, edge_type, props)
               VALUES (?, ?, ?, ?, ?)""",
            (
                requires_edge_id,
                part_id,
                node_id,
                EdgeType.requires_board.value,
                json.dumps({"sequence": sequence}),
            ),
        )
        conn.execute(
            """INSERT INTO edges (id, from_id, to_id, edge_type, props)
               VALUES (?, ?, ?, ?, ?)""",
            (
                targets_edge_id,
                node_id,
                target_gcode_file_id,
                EdgeType.targets.value,
                "{}",
            ),
        )
        if source_row is None:
            conn.execute(
                """INSERT INTO edges (id, from_id, to_id, edge_type, props)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    exported_edge_id,
                    source_sliced_file_id,
                    target_gcode_file_id,
                    EdgeType.exported_to.value,
                    "{}",
                ),
            )
        else:
            exported_edge_id = source_row["id"]
    return (
        get_node(conn, node_id),
        get_edge(conn, requires_edge_id),
        get_edge(conn, targets_edge_id),
        get_edge(conn, exported_edge_id),
    )


def delete_build_part_with_boards(conn: sqlite3.Connection, part_id: str) -> list[str]:
    """Atomically delete a BuildPart and its owned PlannedBoard children."""
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        board_rows = conn.execute(
            """SELECT e.to_id
               FROM edges e JOIN nodes n ON n.id = e.to_id
               WHERE e.from_id = ? AND e.edge_type = ? AND n.type = ?""",
            (part_id, EdgeType.requires_board.value, NodeType.planned_board.value),
        ).fetchall()
        board_ids = [row["to_id"] for row in board_rows]
        for board_id in board_ids:
            owner_count = conn.execute(
                """SELECT COUNT(*) AS count FROM edges
                   WHERE to_id = ? AND edge_type = ?""",
                (board_id, EdgeType.requires_board.value),
            ).fetchone()["count"]
            if owner_count != 1:
                raise ValueError(
                    f"PlannedBoard has ambiguous BuildPart ownership: {board_id}"
                )

        for node_id in [*board_ids, part_id]:
            conn.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
    return [*board_ids, part_id]


def delete_project_with_build_plan(
    conn: sqlite3.Connection,
    project_id: str,
    cascade_build_plan: bool = True,
) -> list[str]:
    """Atomically delete a Project and its owned BuildParts and PlannedBoards."""
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        part_rows = conn.execute(
            """SELECT e.from_id
               FROM edges e JOIN nodes n ON n.id = e.from_id
               WHERE e.to_id = ? AND e.edge_type = ? AND n.type = ?""",
            (project_id, EdgeType.realized_by.value, NodeType.build_part.value),
        ).fetchall()
        part_ids = [row["from_id"] for row in part_rows]
        if part_ids and not cascade_build_plan:
            raise ValueError(
                "Project has a build plan; confirm cascade_build_plan to delete it"
            )
        for part_id in part_ids:
            owner_count = conn.execute(
                """SELECT COUNT(*) AS count FROM edges
                   WHERE from_id = ? AND edge_type = ?""",
                (part_id, EdgeType.realized_by.value),
            ).fetchone()["count"]
            if owner_count != 1:
                raise ValueError(
                    f"BuildPart has ambiguous Project ownership: {part_id}"
                )

        board_ids: list[str] = []
        for part_id in part_ids:
            board_rows = conn.execute(
                """SELECT e.to_id
                   FROM edges e JOIN nodes n ON n.id = e.to_id
                   WHERE e.from_id = ? AND e.edge_type = ? AND n.type = ?""",
                (
                    part_id,
                    EdgeType.requires_board.value,
                    NodeType.planned_board.value,
                ),
            ).fetchall()
            for row in board_rows:
                board_id = row["to_id"]
                owner_count = conn.execute(
                    """SELECT COUNT(*) AS count FROM edges
                       WHERE to_id = ? AND edge_type = ?""",
                    (board_id, EdgeType.requires_board.value),
                ).fetchone()["count"]
                if owner_count != 1:
                    raise ValueError(
                        f"PlannedBoard has ambiguous BuildPart ownership: {board_id}"
                    )
                board_ids.append(board_id)

        for node_id in [*board_ids, *part_ids, project_id]:
            conn.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
    return [*board_ids, *part_ids, project_id]


# ---------------------------------------------------------------------------
# FTS search
# ---------------------------------------------------------------------------


def _fts_quote(query: str) -> str:
    """Convert arbitrary text to a safe FTS5 MATCH expression.

    Splits on non-word characters and wraps each token in double-quotes so
    that FTS5 operators and column-reference syntax in the raw string cannot
    cause parse errors or query injection.
    """
    tokens = re.sub(r"\W+", " ", query).split()
    return " ".join(f'"{t}"' for t in tokens) if tokens else '""'


def search_nodes(conn: sqlite3.Connection, query: str, limit: int = 50) -> list[Node]:
    rows = conn.execute(
        """SELECT n.* FROM nodes n
           JOIN nodes_fts f ON n.id = f.id
           WHERE nodes_fts MATCH ?
           ORDER BY rank
           LIMIT ?""",
        (_fts_quote(query), limit),
    ).fetchall()
    return [_row_to_node(r) for r in rows]
