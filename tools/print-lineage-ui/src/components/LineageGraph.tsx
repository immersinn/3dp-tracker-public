import { useEffect, useCallback, useMemo, type MouseEvent } from 'react'
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  type Node as RFNode,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { toRFEdges, toRFNodes } from '../lib/lineageLayout'
import type { SubGraph, Node as ApiNode } from '../api/client'

interface Props {
  subgraph: SubGraph
  onNodeClick?: (node: ApiNode) => void
  allNodes: ApiNode[]
}

export default function LineageGraph({ subgraph, onNodeClick, allNodes }: Props) {
  const initialNodes = useMemo(
    () => toRFNodes(subgraph.nodes, subgraph.edges),
    [subgraph],
  )
  const initialEdges = useMemo(() => toRFEdges(subgraph.edges), [subgraph])

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges)

  useEffect(() => {
    setNodes(initialNodes)
    setEdges(initialEdges)
  }, [initialNodes, initialEdges, setNodes, setEdges])

  const nodeMap = Object.fromEntries(allNodes.map((n) => [n.id, n]))

  const handleNodeClick = useCallback(
    (_: MouseEvent, rfNode: RFNode) => {
      const node = nodeMap[rfNode.id]
      if (node) onNodeClick?.(node)
    },
    [nodeMap, onNodeClick],
  )

  return (
    <div style={{ height: 500 }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={handleNodeClick}
        fitView
      >
        <Background />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  )
}
