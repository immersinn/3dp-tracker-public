import dagre from '@dagrejs/dagre'
import { MarkerType, Position, type Edge as RFEdge, type Node as RFNode } from '@xyflow/react'
import type { SubGraph, Node as ApiNode } from '../api/client'

const NODE_COLORS: Record<string, string> = {
  Project: '#6366f1',
  SourceLink: '#3b82f6',
  CADFile: '#22c55e',
  SlicedFile: '#14b8a6',
  PrinterProject: '#a855f7',
  GCodeFile: '#f97316',
  DocFile: '#9ca3af',
  Print: '#ef4444',
  FilamentSpool: '#eab308',
}

const NODE_WIDTH = 150
const NODE_HEIGHT = 50

export function applyDagreLayout(nodes: RFNode[], edges: RFEdge[]): RFNode[] {
  const graph = new dagre.graphlib.Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({ rankdir: 'TB' })

  nodes.forEach((n) => {
    graph.setNode(n.id, { width: NODE_WIDTH, height: NODE_HEIGHT })
  })
  edges.forEach((e) => {
    graph.setEdge(e.source, e.target)
  })

  dagre.layout(graph)

  return nodes.map((n) => {
    const { x, y } = graph.node(n.id)
    return {
      ...n,
      position: { x: x - NODE_WIDTH / 2, y: y - NODE_HEIGHT / 2 },
      sourcePosition: Position.Bottom,
      targetPosition: Position.Top,
    }
  })
}

export function toRFNodes(nodes: ApiNode[], edges: SubGraph['edges']): RFNode[] {
  const rfNodes: RFNode[] = nodes.map((n) => ({
    id: n.id,
    type: 'default',
    position: { x: 0, y: 0 },
    data: { label: `${n.type}\n${n.label}` },
    style: {
      background: NODE_COLORS[n.type] ?? '#e5e7eb',
      color: '#fff',
      border: 'none',
      borderRadius: 8,
      fontSize: 11,
      whiteSpace: 'pre-line',
      width: NODE_WIDTH,
    },
  }))
  const rfEdges: RFEdge[] = edges.map((e) => ({
    id: e.id,
    source: e.from_id,
    target: e.to_id,
  }))
  return applyDagreLayout(rfNodes, rfEdges)
}

export function toRFEdges(edges: SubGraph['edges']): RFEdge[] {
  return edges.map((e) => ({
    id: e.id,
    source: e.from_id,
    target: e.to_id,
    label: e.edge_type,
    style: { fontSize: 10 },
    markerEnd: { type: MarkerType.ArrowClosed },
  }))
}
