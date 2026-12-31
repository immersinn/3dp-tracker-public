import { request } from './transport'

export type NodeType =
  | 'Project'
  | 'BuildPart'
  | 'PlannedBoard'
  | 'SourceLink'
  | 'CADFile'
  | 'SlicedFile'
  | 'PrinterProject'
  | 'GCodeFile'
  | 'DocFile'
  | 'Print'
  | 'FilamentSpool'

export type EdgeType =
  | 'INCLUDES'
  | 'REALIZED_BY'
  | 'REQUIRES_BOARD'
  | 'TARGETS'
  | 'REFERENCES'
  | 'SPAWNED'
  | 'DERIVED_FROM'
  | 'SLICED_TO'
  | 'PART_OF'
  | 'EXPORTED_TO'
  | 'DOCUMENTED_BY'
  | 'PRINTED_AS'
  | 'SATISFIES_PLAN'
  | 'USED_SPOOL'

export interface Node {
  id: string
  type: NodeType
  label: string
  meta: Record<string, unknown>
  tags: string[]
  path: string | null
  path_hash: string | null
  created_at: string
  updated_at: string
}

export type PrintResult = 'success' | 'fail' | 'partial'

export interface PrintMeta {
  date?: string
  result?: PrintResult
  printer?: string
  actual_time_s?: number | null
  planned_time_s?: number | null
  notes?: string
  [key: string]: unknown
}

export interface Edge {
  id: string
  from_id: string
  to_id: string
  edge_type: EdgeType
  props: Record<string, unknown>
}

export interface SubGraph {
  nodes: Node[]
  edges: Edge[]
}

export interface ScanSuggestion {
  path: string
  detected_type: NodeType
  label: string
  meta: Record<string, unknown>
}

export interface UpdatePrintExecutionBody {
  gcode_file_id: string
  meta?: Partial<PrintMeta>
  label?: string
  tags?: string[]
}

export interface PrintExecutionUpdate {
  print: Node
  printed_as_edge: Edge
}

// Nodes
export const getNodes = (type?: NodeType, limit?: number, offset?: number) => {
  const params = new URLSearchParams()
  if (type) params.set('type', type)
  if (limit !== undefined) params.set('limit', String(limit))
  if (offset !== undefined) params.set('offset', String(offset))
  const query = params.toString()
  return request<Node[]>('GET', `/nodes${query ? `?${query}` : ''}`)
}
export const createNode = (body: Partial<Node>) => request<Node>('POST', '/nodes', body)
export const getNode = (id: string) => request<Node>('GET', `/nodes/${id}`)
export const updateNode = (id: string, body: Partial<Node>) =>
  request<Node>('PATCH', `/nodes/${id}`, body)
export const deleteNode = (id: string, cascadeBuildPlan = false) =>
  request<void>(
    'DELETE',
    `/nodes/${id}${cascadeBuildPlan ? '?cascade_build_plan=true' : ''}`,
  )

export const updatePrintExecution = (printId: string, body: UpdatePrintExecutionBody) =>
  request<PrintExecutionUpdate>('PATCH', `/prints/${printId}/execution`, body)

// Edges
export const createEdge = (body: Partial<Edge>) => request<Edge>('POST', '/edges', body)
export const getEdges = (fromId?: string, toId?: string) => {
  const params = new URLSearchParams()
  if (fromId) params.set('from_id', fromId)
  if (toId) params.set('to_id', toId)
  return request<Edge[]>('GET', `/edges?${params}`)
}
export const deleteEdge = (id: string) => request<void>('DELETE', `/edges/${id}`)
// Lineage
export const getLineage = (id: string, depth = 3) =>
  request<SubGraph>('GET', `/nodes/${id}/lineage?depth=${depth}`)

// Search
export const search = (q: string) =>
  request<Node[]>('GET', `/search?q=${encodeURIComponent(q)}`)

// Scan
export const scanDir = (root: string) =>
  request<ScanSuggestion[]>('POST', '/scan', { root })

// Projects
export const getProjects = () => request<Node[]>('GET', '/projects')
export const getProject = (id: string) => request<Node>('GET', `/projects/${id}`)

// Meta
export interface ProjectStatusOption {
  value: string
  label: string
}
export const getProjectStatuses = () =>
  request<ProjectStatusOption[]>('GET', '/meta/project-statuses')
export const getTags = () => request<string[]>('GET', '/meta/tags')

export {
  createBuildPart,
  createPlannedBoard,
  getPlannedBoardLogContext,
  getProjectBuildPlan,
  swapPlannedBoardOrder,
  deleteProject,
  type BuildPartCreateBody,
  type BuildPartCreated,
  type BuildPlanBoardSummary,
  type BuildPlanPartSummary,
  type BuildPlanSummary,
  type PlannedBoardCreateBody,
  type PlannedBoardCreated,
  type PlannedBoardLogContext,
  type SlicedFileReference,
} from './lifecycle'

// Agent chat
export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  sources?: ChatSource[]
  evidence?: SemanticEvidence[]
}
export interface ChatSource {
  id: string
  type: string
  label: string
}

export type EvidenceKind =
  | 'ontology'
  | 'application_schema'
  | 'instance_node'
  | 'instance_edge'
  | 'capability_limit'

export interface SemanticEvidence {
  kind: EvidenceKind
  label: string
  ontology_iri: string
  node_id?: string | null
  edge_id?: string | null
  from_node_id?: string | null
  to_node_id?: string | null
  edge_type?: EdgeType | null
}

export type UserEntry = { role: 'user'; content: string }
export type AgentEntry = {
  role: 'assistant'
  content: string
  sources: ChatSource[]
  evidence: SemanticEvidence[]
}
export type ChatEntry = UserEntry | AgentEntry

export interface ChatResponse {
  reply: string
  sources: ChatSource[]
  evidence?: SemanticEvidence[]
}

export const agentChat = (message: string, history: ChatMessage[]) =>
  request<ChatResponse>('POST', '/agent/chat', { message, history })
