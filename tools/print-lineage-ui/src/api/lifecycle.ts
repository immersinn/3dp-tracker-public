import type { Edge, Node } from './client'
import { request } from './transport'

export interface BuildPlanBoardSummary {
  board_id: string
  board_label: string
  notes: string
  sequence: number
  requires_edge_id: string
  gcode_file_id: string | null
  gcode_file_label: string | null
  gcode_file_path: string | null
  completed: boolean
  successful_print_id: string | null
  successful_print_label: string | null
}

export interface SlicedFileReference {
  id: string
  label: string
  path: string | null
}

export interface BuildPlanPartSummary {
  part_id: string
  part_label: string
  description: string
  notes: string
  total_boards: number
  complete_boards: number
  boards: BuildPlanBoardSummary[]
  sliced_file_references: SlicedFileReference[]
}

export interface BuildPlanSummary {
  project_id: string
  project_label: string
  total_parts: number
  complete_parts: number
  total_boards: number
  complete_boards: number
  parts: BuildPlanPartSummary[]
}

export interface PlannedBoardLogContext {
  planned_board_id: string
  planned_board_label: string
  project_id: string | null
  project_label: string | null
  build_part_id: string | null
  build_part_label: string | null
  gcode_file_id: string | null
  gcode_file_label: string | null
  gcode_file_path: string | null
}

export interface BuildPartCreateBody {
  label: string
  meta?: Record<string, unknown>
  tags?: string[]
}

export interface BuildPartCreated {
  part: Node
  realized_by_edge: Edge
}

export interface PlannedBoardCreateBody {
  target_gcode_file_id: string
  source_sliced_file_id?: string
  sequence: number
  label: string
  meta?: Record<string, unknown>
  tags?: string[]
}

export interface PlannedBoardCreated {
  board: Node
  requires_board_edge: Edge
  targets_edge: Edge
  exported_to_edge: Edge
}

export const createBuildPart = (projectId: string, body: BuildPartCreateBody) =>
  request<BuildPartCreated>('POST', `/projects/${projectId}/build-parts`, body)

export const createPlannedBoard = (partId: string, body: PlannedBoardCreateBody) =>
  request<PlannedBoardCreated>('POST', `/build-parts/${partId}/planned-boards`, body)

export const swapPlannedBoardOrder = (
  partId: string,
  boardId: string,
  adjacentBoardId: string,
) =>
  request<Edge[]>('PATCH', `/build-parts/${partId}/board-order`, {
    board_id: boardId,
    adjacent_board_id: adjacentBoardId,
  })

export const getProjectBuildPlan = (projectId: string) =>
  request<BuildPlanSummary>('GET', `/projects/${projectId}/build-plan`)

export const getPlannedBoardLogContext = (plannedBoardId: string) =>
  request<PlannedBoardLogContext>(
    'GET',
    `/planned-boards/${plannedBoardId}/log-context`,
  )

export const deleteProject = (projectId: string, cascadeBuildPlan = false) =>
  request<void>(
    'DELETE',
    `/nodes/${projectId}${cascadeBuildPlan ? '?cascade_build_plan=true' : ''}`,
  )
