import { useCallback, useRef, useState, type ChangeEvent } from 'react'
import { createNode, getNodes, type Node, type NodeType } from '../api/client'

export type BrowseState =
  | { status: 'idle' }
  | { status: 'matched'; filename: string }
  | { status: 'unmatched'; filename: string }
  | { status: 'registering'; filename: string }

interface UseFileBrowseRegisterOptions {
  /** Node type to create when registering an unmatched file (e.g. 'GCodeFile', 'SlicedFile'). */
  nodeType: NodeType
  /** Current list of candidate nodes to match the browsed filename against, by label (case-insensitive). */
  nodes: Node[]
  /** Called with the refreshed node list after a successful register. */
  onNodesChange: (nodes: Node[]) => void
  /** Loads the complete candidate inventory after registration, when needed. */
  refreshNodes?: () => Promise<Node[]>
  /** Called with the matched or newly-registered node's id. */
  onSelect: (nodeId: string) => void
  /** Called with an error message if registration fails. */
  onError?: (message: string) => void
}

/**
 * Encapsulates the "browse a local file, match it against existing graph
 * nodes by filename, or register it inline if unmatched" flow shared by the
 * GCode-file field (Print Log) and the SlicedFile/GCodeFile fields (Project
 * build plan board + master reference forms).
 */
export function useFileBrowseRegister({
  nodeType,
  nodes,
  onNodesChange,
  refreshNodes,
  onSelect,
  onError,
}: UseFileBrowseRegisterOptions) {
  const [browseState, setBrowseState] = useState<BrowseState>({ status: 'idle' })
  const fileInputRef = useRef<HTMLInputElement>(null)

  const reset = useCallback(() => setBrowseState({ status: 'idle' }), [])

  const handleBrowse = useCallback(
    (e: ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0]
      if (!file) return
      const filename = file.name
      const match = nodes.find((n) => n.label.toLowerCase() === filename.toLowerCase())
      if (match) {
        onSelect(match.id)
        setBrowseState({ status: 'matched', filename })
      } else {
        setBrowseState({ status: 'unmatched', filename })
      }
      // reset input so the same file can be re-selected
      e.target.value = ''
    },
    [nodes, onSelect],
  )

  const handleRegister = useCallback(
    async (filename: string) => {
      setBrowseState({ status: 'registering', filename })
      try {
        const node = await createNode({ type: nodeType, label: filename, meta: {} })
        const updated = refreshNodes
          ? await refreshNodes()
          : await getNodes(nodeType)
        onNodesChange(updated)
        onSelect(node.id)
        setBrowseState({ status: 'matched', filename })
      } catch {
        onError?.(`Failed to register ${nodeType}`)
        setBrowseState({ status: 'idle' })
      }
    },
    [nodeType, onNodesChange, refreshNodes, onSelect, onError],
  )

  return { browseState, fileInputRef, handleBrowse, handleRegister, reset }
}
