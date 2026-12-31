import { MarkerType, Position } from '@xyflow/react'
import { describe, expect, it } from 'vitest'

import { applyDagreLayout, toRFEdges, toRFNodes } from './lineageLayout'
import type { Edge, Node } from '../api/client'

function makeNode(id: string, type: Node['type'] = 'CADFile'): Node {
  return {
    id,
    type,
    label: id,
    meta: {},
    tags: [],
    path: null,
    path_hash: null,
    created_at: '2026-01-01T00:00:00.000000',
    updated_at: '2026-01-01T00:00:00.000000',
  }
}

function makeEdge(id: string, fromId: string, toId: string): Edge {
  return {
    id,
    from_id: fromId,
    to_id: toId,
    edge_type: 'DERIVED_FROM',
    props: {},
  }
}

describe('applyDagreLayout', () => {
  it('positions a linear A -> B -> C chain with monotonically increasing y', () => {
    const nodes = toRFNodes(
      [makeNode('a'), makeNode('b'), makeNode('c')],
      [makeEdge('e1', 'a', 'b'), makeEdge('e2', 'b', 'c')],
    )

    const byId = Object.fromEntries(nodes.map((n) => [n.id, n]))
    expect(byId.a.position.y).toBeLessThan(byId.b.position.y)
    expect(byId.b.position.y).toBeLessThan(byId.c.position.y)
  })

  it('sets sourcePosition/targetPosition for TB flow', () => {
    const nodes = applyDagreLayout(
      [
        { id: 'a', type: 'default', position: { x: 0, y: 0 }, data: {} },
        { id: 'b', type: 'default', position: { x: 0, y: 0 }, data: {} },
      ],
      [{ id: 'e1', source: 'a', target: 'b' }],
    )

    for (const node of nodes) {
      expect(node.sourcePosition).toBe(Position.Bottom)
      expect(node.targetPosition).toBe(Position.Top)
    }
  })
})

describe('toRFEdges', () => {
  it('adds a closed arrowhead marker to every edge', () => {
    const edges = toRFEdges([makeEdge('e1', 'a', 'b'), makeEdge('e2', 'b', 'c')])

    for (const edge of edges) {
      expect(edge.markerEnd).toEqual({ type: MarkerType.ArrowClosed })
    }
  })
})
