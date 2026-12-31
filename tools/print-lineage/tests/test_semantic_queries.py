"""Focused tests for fixed, read-only semantic graph queries."""

from __future__ import annotations

import inspect

import pytest

from lineage import db
from lineage.models import Edge, EdgeType, Node, NodeCreate, NodeType
from lineage.semantic_contract import (
    EvidenceKind,
    PlanFulfillmentState,
    ontology_term_iri,
)
from lineage.semantic_queries import (
    EntityNotFoundError,
    EntityResolutionStatus,
    EntityTypeError,
    SemanticQueryService,
    StructuralAmbiguityError,
    _edge_evidence_for,
    find_successful_prints_by_material,
    get_board_execution_details,
    get_project_execution_status,
    resolve_entity,
    trace_print_provenance,
)


def _node(
    conn, node_type: NodeType, label: str, meta: dict[str, object] | None = None
) -> Node:
    return db.upsert_node(
        conn,
        NodeCreate(type=node_type, label=label, meta=meta or {}),
    )


def _edge(conn, from_node: Node, to_node: Node, edge_type: EdgeType, **props):
    return db.add_edge(
        conn,
        db.EdgeCreate(
            from_id=from_node.id,
            to_id=to_node.id,
            edge_type=edge_type,
            props=props,
        ),
    )


def _board(conn, project: Node, label: str, sequence: int) -> tuple[Node, Node, Node]:
    part = _node(conn, NodeType.build_part, f"{label} part")
    board = _node(conn, NodeType.planned_board, f"{label} board")
    target = _node(conn, NodeType.gcode_file, f"{label}.gcode")
    _edge(conn, part, project, EdgeType.realized_by)
    _edge(conn, part, board, EdgeType.requires_board, sequence=sequence)
    _edge(conn, board, target, EdgeType.targets)
    return part, board, target


def _print_attempt(conn, label: str, result: str, gcode: Node, board: Node) -> Node:
    attempt = _node(conn, NodeType.print_, label, {"result": result})
    _edge(conn, gcode, attempt, EdgeType.printed_as)
    _edge(conn, attempt, board, EdgeType.satisfies_plan)
    return attempt


def _completion_evidence(result):
    completion_iris = {
        ontology_term_iri("completesPlan"),
        ontology_term_iri("completedBy"),
    }
    return [
        evidence
        for evidence in result.evidence
        if evidence.ontology_iri in completion_iris
    ]


def test_entity_resolution_requires_disambiguation_and_honors_expected_type(conn):
    project = _node(conn, NodeType.project, "Tower")
    _node(conn, NodeType.gcode_file, "tower")
    before_changes = conn.total_changes

    resolved = resolve_entity(conn, " TOWER ", NodeType.project)
    ambiguous = resolve_entity(conn, "tower")
    wrong_type = resolve_entity(conn, "tower", NodeType.planned_board)

    assert resolved.status == EntityResolutionStatus.resolved
    assert resolved.node == project
    assert [(source.id, source.type, source.label) for source in resolved.sources] == [
        (project.id, "Project", "Tower")
    ]
    assert ambiguous.status == EntityResolutionStatus.disambiguation
    assert [candidate.type for candidate in ambiguous.candidates] == [
        "GCodeFile",
        "Project",
    ]
    assert wrong_type.status == EntityResolutionStatus.no_match
    assert conn.total_changes == before_changes


def test_entity_resolution_rejects_blank_labels_without_reading_or_writing(conn):
    _node(conn, NodeType.project, "Tower")
    before_changes = conn.total_changes

    result = resolve_entity(conn, " \t ")

    assert result.status == EntityResolutionStatus.no_match
    assert result.node is None
    assert result.candidates == []
    assert result.sources == []
    assert result.evidence == []
    assert conn.total_changes == before_changes


def test_material_lookup_filters_to_matching_successful_prints_and_returns_evidence(
    conn,
):
    matching_spool = _node(
        conn,
        NodeType.filament_spool,
        "Egeloo PLA",
        {"material": "PLA", "brand": "Egeloo"},
    )
    other_spool = _node(
        conn,
        NodeType.filament_spool,
        "Other PLA",
        {"material": "PLA", "brand": "Other"},
    )
    success = _node(conn, NodeType.print_, "Successful", {"result": "success"})
    failed = _node(conn, NodeType.print_, "Failed", {"result": "fail"})
    _edge(conn, success, matching_spool, EdgeType.used_spool)
    _edge(conn, failed, matching_spool, EdgeType.used_spool)
    _edge(conn, success, other_spool, EdgeType.used_spool)
    before_changes = conn.total_changes

    result = find_successful_prints_by_material(conn, "pla", "EGELoo")
    empty = find_successful_prints_by_material(conn, "PETG", "Egeloo")

    assert result.prints == [success]
    assert result.spools == [matching_spool]
    assert [edge.edge_type for edge in result.used_spool_edges] == [EdgeType.used_spool]
    assert any(
        evidence.edge_id == result.used_spool_edges[0].id
        and evidence.ontology_iri == ontology_term_iri("usedSpool")
        for evidence in result.evidence
    )
    assert empty.prints == []
    assert empty.sources == []
    assert conn.total_changes == before_changes


def test_execution_status_requires_success_target_match_and_keeps_attempt_evidence(
    conn,
):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, complete_board, complete_target = _board(conn, project, "complete", 1)
    _, mismatch_board, mismatch_target = _board(conn, project, "mismatch", 1)
    _, failed_board, failed_target = _board(conn, project, "failed", 1)
    other_gcode = _node(conn, NodeType.gcode_file, "other.gcode")

    success = _print_attempt(
        conn, "successful target print", "success", complete_target, complete_board
    )
    mismatch = _print_attempt(
        conn, "successful wrong target", "success", other_gcode, mismatch_board
    )
    failed = _print_attempt(conn, "failed attempt", "fail", failed_target, failed_board)
    partial = _print_attempt(
        conn, "partial attempt", "partial", failed_target, failed_board
    )

    status = get_project_execution_status(conn, project.id)
    by_board = {board.board.id: board for board in status.boards}

    assert by_board[complete_board.id].completed is True
    assert by_board[complete_board.id].successful_print == success
    assert by_board[mismatch_board.id].target_gcode == mismatch_target
    assert by_board[mismatch_board.id].completed is False
    assert by_board[mismatch_board.id].attempts == [mismatch]
    assert by_board[failed_board.id].completed is False
    assert by_board[failed_board.id].attempts == [failed, partial]
    assert {source.id for source in status.sources} >= {
        project.id,
        complete_target.id,
        failed.id,
        partial.id,
    }
    assert any(
        evidence.edge_type == EdgeType.satisfies_plan for evidence in status.evidence
    )
    assert status.satisfied_count == 1
    assert status.completed_count == status.satisfied_count
    assert status.attempted_count == 2
    assert status.unstarted_count == 0
    assert status.total_count == 3
    assert status.incomplete_count == (status.attempted_count + status.unstarted_count)
    assert status.completed_boards == [by_board[complete_board.id]]
    assert status.incomplete_boards == [
        by_board[failed_board.id],
        by_board[mismatch_board.id],
    ]
    assert (
        sum((status.satisfied_count, status.attempted_count, status.unstarted_count))
        == status.total_count
    )


def test_execution_status_emits_derived_completion_evidence_for_success(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, target = _board(conn, project, "base", 1)
    successful = _print_attempt(conn, "Successful print", "success", target, board)
    before_changes = conn.total_changes

    status = get_project_execution_status(conn, project.id)

    assert [
        (
            evidence.kind,
            evidence.label,
            evidence.ontology_iri,
            evidence.edge_id,
            evidence.from_node_id,
            evidence.to_node_id,
            evidence.edge_type,
        )
        for evidence in _completion_evidence(status)
    ] == [
        (
            EvidenceKind.instance_edge,
            f"{successful.label} completes plan {board.label}",
            ontology_term_iri("completesPlan"),
            None,
            successful.id,
            board.id,
            None,
        ),
        (
            EvidenceKind.instance_edge,
            f"{board.label} completed by {successful.label}",
            ontology_term_iri("completedBy"),
            None,
            board.id,
            successful.id,
            None,
        ),
    ]
    assert conn.total_changes == before_changes


def test_execution_status_emits_completion_evidence_for_every_success(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, target = _board(conn, project, "base", 1)
    first = _print_attempt(conn, "First success", "success", target, board)
    second = _print_attempt(conn, "Second success", "success", target, board)

    evidence = _completion_evidence(get_project_execution_status(conn, project.id))

    assert [
        (item.ontology_iri, item.from_node_id, item.to_node_id) for item in evidence
    ] == [
        (ontology_term_iri("completesPlan"), first.id, board.id),
        (ontology_term_iri("completedBy"), board.id, first.id),
        (ontology_term_iri("completesPlan"), second.id, board.id),
        (ontology_term_iri("completedBy"), board.id, second.id),
    ]


def test_execution_status_emits_no_completion_evidence_without_qualifying_attempt(
    conn,
):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, target = _board(conn, project, "base", 1)
    other_gcode = _node(conn, NodeType.gcode_file, "other.gcode")
    _print_attempt(conn, "Failed", "fail", target, board)
    _print_attempt(conn, "Partial", "partial", target, board)
    _print_attempt(conn, "Mismatched", "success", other_gcode, board)

    status = get_project_execution_status(conn, project.id)

    assert status.boards[0].completing_prints == []
    assert _completion_evidence(status) == []


def test_execution_status_rejects_ambiguous_targets_deterministically(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, _ = _board(conn, project, "base", 1)
    second_target = _node(conn, NodeType.gcode_file, "base-alt.gcode")
    _edge(conn, board, second_target, EdgeType.targets)

    with pytest.raises(
        StructuralAmbiguityError,
        match="Ambiguous PlannedBoard TARGETS relationship",
    ):
        get_project_execution_status(conn, project.id)


def test_execution_status_rejects_board_shared_by_multiple_parts(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, _ = _board(conn, project, "base", 1)
    second_part = _node(conn, NodeType.build_part, "second part")
    _edge(conn, second_part, project, EdgeType.realized_by)
    _edge(conn, second_part, board, EdgeType.requires_board, sequence=2)
    before_changes = conn.total_changes

    with pytest.raises(
        StructuralAmbiguityError,
        match="Ambiguous PlannedBoard REQUIRES_BOARD relationship",
    ):
        get_project_execution_status(conn, project.id)

    assert conn.total_changes == before_changes


def test_execution_status_rejects_duplicate_board_sequences(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    part = _node(conn, NodeType.build_part, "base part")
    first_board = _node(conn, NodeType.planned_board, "first board")
    second_board = _node(conn, NodeType.planned_board, "second board")
    _edge(conn, part, project, EdgeType.realized_by)
    _edge(conn, part, first_board, EdgeType.requires_board, sequence=1)
    _edge(conn, part, second_board, EdgeType.requires_board, sequence=1)
    before_changes = conn.total_changes

    with pytest.raises(
        StructuralAmbiguityError,
        match="Ambiguous BuildPart REQUIRES_BOARD sequence",
    ):
        get_project_execution_status(conn, project.id)

    assert conn.total_changes == before_changes


@pytest.mark.parametrize("sequence", [True, 0, "first"])
def test_execution_status_rejects_invalid_board_sequence_values(conn, sequence):
    project = _node(conn, NodeType.project, "Hydro Tower")
    part = _node(conn, NodeType.build_part, "base part")
    board = _node(conn, NodeType.planned_board, "base board")
    _edge(conn, part, project, EdgeType.realized_by)
    _edge(conn, part, board, EdgeType.requires_board, sequence=sequence)
    before_changes = conn.total_changes

    with pytest.raises(
        StructuralAmbiguityError,
        match="Ambiguous BuildPart REQUIRES_BOARD sequence",
    ):
        get_project_execution_status(conn, project.id)

    assert conn.total_changes == before_changes


def test_execution_status_reports_missing_target_and_attempt_evidence(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    part = _node(conn, NodeType.build_part, "base part")
    board = _node(conn, NodeType.planned_board, "base board")
    _edge(conn, part, project, EdgeType.realized_by)
    _edge(conn, part, board, EdgeType.requires_board, sequence=1)
    before_changes = conn.total_changes

    status = get_project_execution_status(conn, project.id)

    assert status.incomplete_boards == status.boards
    assert status.boards[0].target_gcode is None
    assert status.boards[0].fulfillment_state == PlanFulfillmentState.unstarted
    assert status.boards[0].attempts == []
    assert status.boards[0].missing_segments == [
        "PlannedBoard --TARGETS--> GCodeFile",
        "Print --SATISFIES_PLAN--> PlannedBoard",
    ]
    assert conn.total_changes == before_changes


def test_execution_status_reports_attempt_missing_execution_evidence(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, _ = _board(conn, project, "base", 1)
    attempt = _node(conn, NodeType.print_, "unlinked attempt", {"result": "success"})
    _edge(conn, attempt, board, EdgeType.satisfies_plan)
    before_changes = conn.total_changes

    status = get_project_execution_status(conn, project.id)

    assert status.boards[0].completed is False
    assert status.boards[0].fulfillment_state == PlanFulfillmentState.attempted
    assert status.boards[0].attempts == [attempt]
    assert status.boards[0].missing_segments == ["GCodeFile --PRINTED_AS--> Print"]
    assert conn.total_changes == before_changes


def test_execution_status_keeps_all_successes_and_primary_print_material_only(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, target = _board(conn, project, "base", 1)
    primary = _print_attempt(conn, "A primary", "success", target, board)
    later = _print_attempt(conn, "B later", "success", target, board)
    failed = _print_attempt(conn, "failed", "fail", target, board)
    primary_spool_a = _node(conn, NodeType.filament_spool, "Primary spool A")
    primary_spool_b = _node(conn, NodeType.filament_spool, "Primary spool B")
    later_spool = _node(conn, NodeType.filament_spool, "Later spool")
    failed_spool = _node(conn, NodeType.filament_spool, "Failed spool")
    _edge(conn, primary, primary_spool_a, EdgeType.used_spool)
    _edge(conn, primary, primary_spool_b, EdgeType.used_spool)
    _edge(conn, later, later_spool, EdgeType.used_spool)
    _edge(conn, failed, failed_spool, EdgeType.used_spool)

    result = get_project_execution_status(conn, project.id).boards[0]

    assert result.fulfillment_state == PlanFulfillmentState.satisfied
    assert result.completed is True
    assert result.successful_print == primary
    assert result.primary_completing_print == primary
    assert result.completing_prints == [primary, later]
    assert result.attempts == [primary, later, failed]
    assert result.actual_gcodes == [target]
    assert result.primary_completing_print_spools == [
        primary_spool_a,
        primary_spool_b,
    ]
    assert later_spool not in result.primary_completing_print_spools
    assert failed_spool not in result.primary_completing_print_spools


def test_execution_status_reports_missing_primary_print_spool_evidence(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, target = _board(conn, project, "base", 1)
    _print_attempt(conn, "successful", "success", target, board)

    result = get_project_execution_status(conn, project.id).boards[0]

    assert result.completed is True
    assert result.primary_completing_print_spools == []
    assert result.missing_segments == ["Print --USED_SPOOL--> FilamentSpool"]


def test_execution_status_rejects_attempt_with_multiple_actual_gcodes(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, board, target = _board(conn, project, "base", 1)
    attempt = _print_attempt(conn, "successful", "success", target, board)
    other = _node(conn, NodeType.gcode_file, "other.gcode")
    _edge(conn, other, attempt, EdgeType.printed_as)

    with pytest.raises(
        StructuralAmbiguityError,
        match="Ambiguous Print PRINTED_AS relationship",
    ):
        get_project_execution_status(conn, project.id)


def test_board_execution_details_batches_ids_and_handles_scoped_duplicate_labels(conn):
    first_project = _node(conn, NodeType.project, "First project")
    second_project = _node(conn, NodeType.project, "Second project")
    _, first_board, shared_target = _board(conn, first_project, "shared", 1)
    _, second_board, second_target = _board(conn, second_project, "other", 1)
    second_board = db.update_node(
        conn,
        second_board.id,
        db.NodeUpdate(label=first_board.label),
    )
    _print_attempt(conn, "first print", "success", shared_target, first_board)
    _print_attempt(conn, "second print", "success", second_target, second_board)

    ambiguous = get_board_execution_details(conn, exact_label=first_board.label)
    scoped = get_board_execution_details(
        conn,
        exact_label=first_board.label,
        project_id=first_project.id,
    )
    batch = get_board_execution_details(
        conn, board_ids=[first_board.id, second_board.id, first_board.id]
    )

    assert ambiguous.status == EntityResolutionStatus.disambiguation
    assert {candidate.id for candidate in ambiguous.candidates} == {
        first_board.id,
        second_board.id,
    }
    assert scoped.status == EntityResolutionStatus.resolved
    assert [item.board.id for item in scoped.boards] == [first_board.id]
    assert batch.status == EntityResolutionStatus.resolved
    assert {item.board.id for item in batch.boards} == {
        first_board.id,
        second_board.id,
    }


def test_project_and_board_details_emit_identical_completion_evidence(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, first_board, first_target = _board(conn, project, "first", 1)
    _, second_board, second_target = _board(conn, project, "second", 2)
    _print_attempt(conn, "First success", "success", first_target, first_board)
    _print_attempt(conn, "Second success", "success", second_target, second_board)

    project_status = get_project_execution_status(conn, project.id)
    board_details = get_board_execution_details(
        conn,
        board_ids=[second_board.id, first_board.id, second_board.id],
    )

    assert _completion_evidence(project_status) == _completion_evidence(board_details)
    assert len(_completion_evidence(board_details)) == 4


def test_board_execution_details_include_only_selected_board_organization_edges(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    selected_part = _node(conn, NodeType.build_part, "Selected part")
    unrelated_part = _node(conn, NodeType.build_part, "Unrelated part")
    selected_board = _node(conn, NodeType.planned_board, "Selected board")
    unrelated_board = _node(conn, NodeType.planned_board, "Unrelated board")
    selected_target = _node(conn, NodeType.gcode_file, "selected.gcode")
    unrelated_target = _node(conn, NodeType.gcode_file, "unrelated.gcode")
    _edge(conn, selected_part, project, EdgeType.realized_by)
    _edge(conn, unrelated_part, project, EdgeType.realized_by)
    _edge(conn, selected_part, selected_board, EdgeType.requires_board, sequence=1)
    _edge(conn, unrelated_part, unrelated_board, EdgeType.requires_board, sequence=1)
    _edge(conn, selected_board, selected_target, EdgeType.targets)
    _edge(conn, unrelated_board, unrelated_target, EdgeType.targets)
    _print_attempt(conn, "selected success", "success", selected_target, selected_board)

    result = get_board_execution_details(
        conn,
        board_ids=[selected_board.id],
        project_id=project.id,
    )

    requires_edge_ids = {
        evidence.edge_id
        for evidence in result.evidence
        if evidence.edge_type == EdgeType.requires_board
    }
    realized_edge_ids = {
        evidence.edge_id
        for evidence in result.evidence
        if evidence.edge_type == EdgeType.realized_by
    }
    assert requires_edge_ids == {
        edge.id
        for edge in db.get_edges(
            conn, from_id=selected_part.id, edge_type=EdgeType.requires_board
        )
        if edge.to_id == selected_board.id
    }
    assert realized_edge_ids == {
        edge.id
        for edge in db.get_edges(
            conn, from_id=selected_part.id, edge_type=EdgeType.realized_by
        )
    }
    assert not any(
        evidence.edge_type == EdgeType.requires_board
        and evidence.from_node_id == unrelated_part.id
        for evidence in result.evidence
    )
    assert not any(
        evidence.edge_type == EdgeType.realized_by
        and evidence.from_node_id == unrelated_part.id
        for evidence in result.evidence
    )
    assert all(
        evidence.to_node_id != unrelated_board.id
        for evidence in result.evidence
        if evidence.edge_type == EdgeType.requires_board
    )


def test_repeated_boards_targeting_same_gcode_are_evaluated_independently(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    part = _node(conn, NodeType.build_part, "shared part")
    first = _node(conn, NodeType.planned_board, "First board")
    second = _node(conn, NodeType.planned_board, "Second board")
    target = _node(conn, NodeType.gcode_file, "shared.gcode")
    _edge(conn, part, project, EdgeType.realized_by)
    _edge(conn, part, first, EdgeType.requires_board, sequence=1)
    _edge(conn, part, second, EdgeType.requires_board, sequence=2)
    _edge(conn, first, target, EdgeType.targets)
    _edge(conn, second, target, EdgeType.targets)
    _print_attempt(conn, "first success", "success", target, first)

    status = get_project_execution_status(conn, project.id)
    by_id = {item.board.id: item for item in status.boards}

    assert by_id[first.id].fulfillment_state == PlanFulfillmentState.satisfied
    assert by_id[second.id].fulfillment_state == PlanFulfillmentState.unstarted
    assert status.satisfied_count == 1
    assert status.unstarted_count == 1


def test_execution_status_rejects_attempt_satisfying_multiple_boards(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    _, first_board, _ = _board(conn, project, "first", 1)
    _, second_board, _ = _board(conn, project, "second", 1)
    attempt = _node(conn, NodeType.print_, "ambiguous attempt", {"result": "success"})
    _edge(conn, attempt, first_board, EdgeType.satisfies_plan)
    _edge(conn, attempt, second_board, EdgeType.satisfies_plan)
    before_changes = conn.total_changes

    with pytest.raises(
        StructuralAmbiguityError,
        match="Ambiguous Print SATISFIES_PLAN relationship",
    ):
        get_project_execution_status(conn, project.id)

    assert conn.total_changes == before_changes


def test_execution_status_and_trace_reject_wrong_node_types(conn):
    project = _node(conn, NodeType.project, "Hydro Tower")
    gcode = _node(conn, NodeType.gcode_file, "base.gcode")

    with pytest.raises(EntityTypeError, match="Expected Project"):
        get_project_execution_status(conn, gcode.id)
    with pytest.raises(EntityTypeError, match="Expected Print"):
        trace_print_provenance(conn, project.id)


@pytest.mark.parametrize(
    ("query", "node_type", "message"),
    [
        (get_project_execution_status, NodeType.project, "Node not found"),
        (trace_print_provenance, NodeType.print_, "Node not found"),
    ],
)
def test_id_backed_semantic_queries_reject_unknown_nodes(
    conn, query, node_type, message
):
    missing_id = f"missing-{node_type.value}"
    before_changes = conn.total_changes

    with pytest.raises(EntityNotFoundError, match=message):
        query(conn, missing_id)

    assert conn.total_changes == before_changes


def test_provenance_trace_returns_concrete_source_to_material_path(conn):
    source = _node(conn, NodeType.source_link, "Source design")
    cad = _node(conn, NodeType.cad_file, "tower.FCStd")
    sliced = _node(conn, NodeType.sliced_file, "tower.3mf")
    gcode = _node(conn, NodeType.gcode_file, "tower.gcode")
    print_ = _node(conn, NodeType.print_, "Tower base", {"result": "success"})
    spool = _node(conn, NodeType.filament_spool, "Egeloo PLA")
    _edge(conn, source, cad, EdgeType.spawned)
    _edge(conn, cad, sliced, EdgeType.sliced_to)
    _edge(conn, sliced, gcode, EdgeType.exported_to)
    _edge(conn, gcode, print_, EdgeType.printed_as)
    _edge(conn, print_, spool, EdgeType.used_spool)

    trace = trace_print_provenance(conn, print_.id)

    assert [node.id for node in trace.nodes] == [
        print_.id,
        gcode.id,
        sliced.id,
        cad.id,
        source.id,
        spool.id,
    ]
    assert trace.missing_segments == []
    assert {edge.id for edge in trace.edges} == {
        edge.id
        for edge in db.get_edges(conn)
        if edge.edge_type
        in {
            EdgeType.spawned,
            EdgeType.sliced_to,
            EdgeType.exported_to,
            EdgeType.printed_as,
            EdgeType.used_spool,
        }
    }
    assert any(
        evidence.kind == EvidenceKind.instance_edge
        and evidence.ontology_iri == ontology_term_iri("usedSpool")
        for evidence in trace.evidence
    )


def test_provenance_reports_each_cad_input_missing_its_source_link(conn):
    source = _node(conn, NodeType.source_link, "Known source")
    sourced_cad = _node(conn, NodeType.cad_file, "sourced.FCStd")
    unsourced_cad = _node(conn, NodeType.cad_file, "unsourced.FCStd")
    sliced = _node(conn, NodeType.sliced_file, "combined.3mf")
    gcode = _node(conn, NodeType.gcode_file, "combined.gcode")
    print_ = _node(conn, NodeType.print_, "Combined print")
    spool = _node(conn, NodeType.filament_spool, "PLA")
    _edge(conn, source, sourced_cad, EdgeType.spawned)
    _edge(conn, sourced_cad, sliced, EdgeType.sliced_to)
    _edge(conn, unsourced_cad, sliced, EdgeType.sliced_to)
    _edge(conn, sliced, gcode, EdgeType.exported_to)
    _edge(conn, gcode, print_, EdgeType.printed_as)
    _edge(conn, print_, spool, EdgeType.used_spool)

    trace = trace_print_provenance(conn, print_.id)

    assert [segment.label for segment in trace.missing_segments] == [
        "SourceLink --SPAWNED--> CADFile or CADFile --DERIVED_FROM--> SourceLink"
    ]
    assert [
        evidence.node_id
        for evidence in trace.evidence
        if evidence.label == "Missing: SourceLink --SPAWNED--> CADFile or "
        "CADFile --DERIVED_FROM--> SourceLink"
    ] == [unsourced_cad.id]


def test_provenance_reports_missing_segments_without_mutating_database(conn):
    print_ = _node(conn, NodeType.print_, "Unlinked print", {"result": "partial"})
    before_changes = conn.total_changes

    trace = SemanticQueryService(conn).trace_print_provenance(print_.id)

    assert [segment.label for segment in trace.missing_segments] == [
        "GCodeFile --PRINTED_AS--> Print",
        "SlicedFile --EXPORTED_TO--> GCodeFile",
        "CADFile --SLICED_TO--> SlicedFile",
        "SourceLink --SPAWNED--> CADFile or CADFile --DERIVED_FROM--> SourceLink",
        "Print --USED_SPOOL--> FilamentSpool",
    ]
    assert {
        evidence.label
        for evidence in trace.evidence
        if evidence.kind == EvidenceKind.ontology
    } == {
        "Missing: GCodeFile --PRINTED_AS--> Print",
        "Missing: SlicedFile --EXPORTED_TO--> GCodeFile",
        "Missing: CADFile --SLICED_TO--> SlicedFile",
        "Missing: SourceLink --SPAWNED--> CADFile or "
        "CADFile --DERIVED_FROM--> SourceLink",
        "Missing: Print --USED_SPOOL--> FilamentSpool",
    }
    assert [
        evidence.node_id
        for evidence in trace.evidence
        if evidence.label == "Missing: SourceLink --SPAWNED--> CADFile or "
        "CADFile --DERIVED_FROM--> SourceLink"
    ] == [None]
    assert conn.total_changes == before_changes


def test_query_helpers_skip_missing_edges_and_handle_empty_or_ambiguous_relationships(
    conn,
):
    project = _node(conn, NodeType.project, "Hydro Tower")
    board = _node(conn, NodeType.planned_board, "Base board")
    ghost_edge = Edge(
        id="ghost-edge",
        from_id=project.id,
        to_id="missing-node",
        edge_type=EdgeType.targets,
    )

    assert _edge_evidence_for(conn, [ghost_edge]) == []

    segment = SemanticQueryService._missing_segment("usedSpool")
    assert segment.label == "Print --USED_SPOOL--> FilamentSpool"
    assert segment.ontology_iri == ontology_term_iri("usedSpool")
    assert segment.available is False

    assert SemanticQueryService._exactly_one([], "Print") is None
    with pytest.raises(StructuralAmbiguityError, match="Ambiguous Print relationship"):
        SemanticQueryService._exactly_one(
            [
                Edge(
                    id="e1",
                    from_id=project.id,
                    to_id=board.id,
                    edge_type=EdgeType.realized_by,
                ),
                Edge(
                    id="e2",
                    from_id=project.id,
                    to_id=board.id,
                    edge_type=EdgeType.realized_by,
                ),
            ],
            "Print",
        )


def test_service_has_no_generated_query_text_parameter():
    for method in (
        SemanticQueryService.resolve_entity,
        SemanticQueryService.find_successful_prints_by_material,
        SemanticQueryService.get_project_execution_status,
        SemanticQueryService.trace_print_provenance,
    ):
        assert "query" not in inspect.signature(method).parameters
