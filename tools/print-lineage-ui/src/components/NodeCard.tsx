import { Node, Edge, deleteEdge } from '../api/client'

const TYPE_COLORS: Record<string, string> = {
  Project: 'bg-indigo-100 border-indigo-400',
  BuildPart: 'bg-fuchsia-100 border-fuchsia-400',
  PlannedBoard: 'bg-cyan-100 border-cyan-400',
  SourceLink: 'bg-blue-100 border-blue-400',
  CADFile: 'bg-green-100 border-green-400',
  SlicedFile: 'bg-teal-100 border-teal-400',
  PrinterProject: 'bg-purple-100 border-purple-400',
  GCodeFile: 'bg-orange-100 border-orange-400',
  DocFile: 'bg-gray-100 border-gray-400',
  Print: 'bg-red-100 border-red-400',
  FilamentSpool: 'bg-yellow-100 border-yellow-400',
}

interface Props {
  node: Node
  edges: Edge[]
  onRefresh?: () => void
  statusColor?: string
}

export default function NodeCard({ node, edges, onRefresh, statusColor }: Props) {
  const colorClass = statusColor ?? (TYPE_COLORS[node.type] ?? 'bg-white border-gray-300')

  async function handleDeleteEdge(edgeId: string) {
    await deleteEdge(edgeId)
    onRefresh?.()
  }

  return (
    <div className={`border-2 rounded-lg p-4 ${colorClass}`}>
      <div className="flex items-start justify-between gap-2">
        <div>
          <span className="text-xs font-mono text-gray-500">{node.type}</span>
          <h3 className="font-semibold text-gray-800">{node.label}</h3>
          {node.path && (
            <p className="text-xs text-gray-500 break-all mt-1">{node.path}</p>
          )}
          {node.tags.length > 0 && (
            <div className="flex flex-wrap gap-1 mt-2">
              {node.tags.map((t) => (
                <span
                  key={t}
                  className="px-1.5 py-0.5 text-xs bg-white border border-gray-300 rounded"
                >
                  {t}
                </span>
              ))}
            </div>
          )}
        </div>
        <span className="text-xs text-gray-400 font-mono shrink-0">
          {node.id.slice(0, 8)}
        </span>
      </div>

      {Object.keys(node.meta).length > 0 && (
        <div className="mt-3 text-xs space-y-0.5">
          {Object.entries(node.meta).map(([k, v]) => (
            <div key={k} className="flex gap-2">
              <span className="text-gray-500 shrink-0">{k}:</span>
              <span className="text-gray-700 font-mono">{String(v)}</span>
            </div>
          ))}
        </div>
      )}

      {edges.length > 0 && (
        <div className="mt-3 border-t pt-2">
          <p className="text-xs text-gray-500 mb-1">Connected edges</p>
          <ul className="space-y-0.5">
            {edges.map((e) => (
              <li key={e.id} className="flex items-center justify-between text-xs">
                <span className="font-mono text-gray-600">
                  {e.from_id === node.id ? '→' : '←'} {e.edge_type}{' '}
                  <span className="text-gray-400">
                    {e.from_id === node.id
                      ? e.to_id.slice(0, 8)
                      : e.from_id.slice(0, 8)}
                  </span>
                </span>
                <button
                  onClick={() => handleDeleteEdge(e.id)}
                  className="text-red-400 hover:text-red-600 ml-2"
                  title="Remove edge"
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
