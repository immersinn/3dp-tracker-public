import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { Node, SubGraph, getNodes, getLineage } from '../api/client'
import LineageGraph from '../components/LineageGraph'
import NodeCard from '../components/NodeCard'

export default function Lineage() {
  const { id: paramId } = useParams<{ id: string }>()
  const [allNodes, setAllNodes] = useState<Node[]>([])
  const [selectedId, setSelectedId] = useState(paramId ?? '')
  const [depth, setDepth] = useState(3)
  const [subgraph, setSubgraph] = useState<SubGraph>({ nodes: [], edges: [] })
  const [selected, setSelected] = useState<Node | null>(null)

  useEffect(() => {
    getNodes().then(setAllNodes)
  }, [])

  useEffect(() => {
    if (paramId) setSelectedId(paramId)
  }, [paramId])

  useEffect(() => {
    if (!selectedId) return
    getLineage(selectedId, depth).then(setSubgraph)
  }, [selectedId, depth])

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-700 mb-4">Lineage Graph</h1>

      <div className="flex flex-wrap gap-3 mb-4 items-center">
        <div className="flex-1 min-w-48">
          <label className="block text-xs text-gray-500 mb-0.5">Root node</label>
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full border rounded px-2 py-1 text-sm"
          >
            <option value="">— pick a node —</option>
            {allNodes.map((n) => (
              <option key={n.id} value={n.id}>
                [{n.type}] {n.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-0.5">Depth: {depth}</label>
          <input
            type="range"
            min={1}
            max={8}
            value={depth}
            onChange={(e) => setDepth(Number(e.target.value))}
            className="w-32"
          />
        </div>
      </div>

      {subgraph.nodes.length > 0 ? (
        <div className="border rounded-lg overflow-hidden mb-4">
          <LineageGraph
            subgraph={subgraph}
            allNodes={allNodes}
            onNodeClick={(n) => setSelected(n)}
          />
        </div>
      ) : (
        <div className="border rounded-lg flex items-center justify-center h-48 text-gray-400 mb-4">
          Select a node to view its lineage
        </div>
      )}

      {selected && (
        <div className="mt-4">
          <h2 className="text-sm font-semibold text-gray-600 mb-2">Selected node</h2>
          <NodeCard node={selected} edges={[]} />
        </div>
      )}
    </div>
  )
}
