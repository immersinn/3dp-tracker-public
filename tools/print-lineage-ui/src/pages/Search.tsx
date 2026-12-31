import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import {
  type AgentEntry,
  type ChatEntry,
  type ChatMessage,
  type ChatSource,
  type Node,
  type SemanticEvidence,
  agentChat,
  search as apiSearch,
} from '../api/client'
import { useToast } from '../hooks/useToast'

const TYPE_COLORS: Record<string, string> = {
  Project: 'text-indigo-600',
  SourceLink: 'text-blue-600',
  CADFile: 'text-green-600',
  SlicedFile: 'text-teal-600',
  PrinterProject: 'text-purple-600',
  GCodeFile: 'text-orange-600',
  DocFile: 'text-gray-600',
  Print: 'text-red-600',
  FilamentSpool: 'text-yellow-600',
}

function SourceList({ sources }: { sources: ChatSource[] }) {
  const [open, setOpen] = useState(false)
  if (sources.length === 0) return null
  const label = sources.length === 1 ? '1 source' : `${sources.length} sources`
  return (
    <div className="mt-2">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        className="text-xs text-gray-400 hover:text-gray-600"
      >
        {open ? 'Hide sources' : `Show ${label}`}
      </button>
      {open && (
        <div className="flex flex-wrap gap-1 mt-1">
          {sources.map((s) => (
            <Link
              key={s.id}
              to={`/lineage/${s.id}`}
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-gray-100 hover:bg-gray-200 text-xs"
            >
              <span className={`font-medium ${TYPE_COLORS[s.type] ?? 'text-gray-600'}`}>
                {s.type}
              </span>
              <span className="text-gray-700">{s.label}</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}

function EvidenceList({ evidence }: { evidence: SemanticEvidence[] }) {
  const [open, setOpen] = useState(false)
  if (evidence.length === 0) return null
  const label =
    evidence.length === 1
      ? '1 semantic evidence item'
      : `${evidence.length} semantic evidence items`

  return (
    <div className="mt-2">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((isOpen) => !isOpen)}
        className="text-xs text-gray-400 hover:text-gray-600"
      >
        {open ? 'Hide semantic evidence' : `Show ${label}`}
      </button>
      {open && (
        <ul
          aria-label="Semantic evidence"
          className="mt-1 space-y-1 text-xs text-gray-600"
        >
          {evidence.map((item, index) => (
            <li
              key={`${item.kind}-${item.ontology_iri}-${item.edge_id ?? item.node_id ?? index}`}
              className="rounded bg-gray-100 px-2 py-1"
            >
              <p className="font-medium text-gray-700">{item.label}</p>
              <p>
                Kind: {item.kind.replace(/_/g, ' ')} · Ontology: {item.ontology_iri}
              </p>
              {(item.node_id ||
                item.edge_id ||
                item.from_node_id ||
                item.to_node_id ||
                item.edge_type) && (
                <p>
                  {[
                    item.node_id && `Node: ${item.node_id}`,
                    item.edge_id && `Edge: ${item.edge_id}`,
                    item.from_node_id && `From: ${item.from_node_id}`,
                    item.to_node_id && `To: ${item.to_node_id}`,
                    item.edge_type && `Type: ${item.edge_type}`,
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default function Search() {
  const showToast = useToast()

  // Keyword search state
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<Node[]>([])
  const [loading, setLoading] = useState(false)

  // AI chat state
  const [entries, setEntries] = useState<ChatEntry[]>([])
  const [aiInput, setAiInput] = useState('')
  const [aiLoading, setAiLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [entries])

  async function handleSearch(e: FormEvent) {
    e.preventDefault()
    if (!query.trim()) return
    setLoading(true)
    try {
      setResults(await apiSearch(query))
    } catch {
      setResults([])
      showToast('Search failed — check that the API is reachable', 'error')
    } finally {
      setLoading(false)
    }
  }

  async function handleAiSubmit(e: FormEvent) {
    e.preventDefault()
    const msg = aiInput.trim()
    if (!msg || aiLoading) return

    setErrorMsg(null)
    setAiInput('')
    setEntries((prev) => [...prev, { role: 'user', content: msg }])

    const history: ChatMessage[] = entries.map((entry) =>
      entry.role === 'assistant'
        ? {
            role: 'assistant',
            content: entry.content,
            sources: entry.sources,
            evidence: entry.evidence,
          }
        : { role: 'user', content: entry.content },
    )

    setAiLoading(true)
    try {
      const { reply, sources, evidence = [] } = await agentChat(msg, history)
      setEntries((prev) => [
        ...prev,
        { role: 'assistant', content: reply, sources, evidence },
      ])
    } catch (err: unknown) {
      let msg503 = false
      let msg502 = false
      if (err instanceof Error) {
        msg503 = err.message.includes('503')
        msg502 = err.message.includes('502')
      }
      if (msg503) {
        setErrorMsg('Agent not available — check server configuration')
      } else if (msg502) {
        setErrorMsg('Agent request failed — try again shortly')
      } else {
        setErrorMsg('Something went wrong — please try again')
      }
    } finally {
      setAiLoading(false)
    }
  }

  return (
    <div className="p-6 max-w-3xl mx-auto space-y-8">
      <h1 className="text-2xl font-bold text-gray-700">Search</h1>

      {/* Keyword search */}
      <section>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">
          Keyword
        </h2>
        <form onSubmit={handleSearch} className="flex gap-2 mb-4">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder='Search labels and tags (e.g. "benchy" or "hydro")'
            className="flex-1 border rounded px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-4 py-2 bg-gray-700 text-white rounded text-sm hover:bg-gray-800 disabled:opacity-50"
          >
            {loading ? '…' : 'Search'}
          </button>
        </form>

        {results.length > 0 && (
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="border-b text-left text-xs text-gray-500 uppercase">
                <th className="pb-2 pr-4">Type</th>
                <th className="pb-2 pr-4">Label</th>
                <th className="pb-2 pr-4">Tags</th>
                <th className="pb-2">Path</th>
              </tr>
            </thead>
            <tbody>
              {results.map((n) => (
                <tr key={n.id} className="border-b hover:bg-gray-50">
                  <td className={`py-2 pr-4 font-medium ${TYPE_COLORS[n.type] ?? ''}`}>
                    {n.type}
                  </td>
                  <td className="py-2 pr-4">
                    <Link
                      to={`/lineage/${n.id}`}
                      className="hover:underline text-gray-800"
                    >
                      {n.label}
                    </Link>
                  </td>
                  <td className="py-2 pr-4 text-gray-500">{n.tags.join(' ')}</td>
                  <td className="py-2 text-gray-400 font-mono text-xs break-all">
                    {n.path ?? '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {results.length === 0 && query && !loading && (
          <p className="text-gray-400 text-center py-6">
            No results for &quot;{query}&quot;
          </p>
        )}
      </section>

      <hr className="border-gray-200" />

      {/* AI chat */}
      <section>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">
          Ask AI
        </h2>
        <div className="flex flex-col gap-3">
          {/* Message history */}
          <div className="flex flex-col gap-3 min-h-[160px] max-h-[420px] overflow-y-auto border rounded p-3 bg-gray-50">
            {entries.length === 0 && (
              <p className="text-gray-400 text-sm text-center py-6">
                Ask a question about your print history, projects, or filament…
              </p>
            )}
            {entries.map((entry, i) =>
              entry.role === 'user' ? (
                <div key={i} className="flex justify-end">
                  <div className="max-w-[75%] bg-gray-700 text-white rounded-2xl rounded-tr-sm px-4 py-2 text-sm">
                    {entry.content}
                  </div>
                </div>
              ) : (
                <div key={i} className="flex flex-col items-start">
                  <div className="max-w-[85%] bg-white border rounded-2xl rounded-tl-sm px-4 py-2 text-sm text-gray-800 whitespace-pre-wrap">
                    {entry.content}
                  </div>
                  <SourceList sources={(entry as AgentEntry).sources} />
                  <EvidenceList evidence={(entry as AgentEntry).evidence} />
                </div>
              ),
            )}
            {aiLoading && (
              <div className="flex items-start">
                <div className="bg-white border rounded-2xl rounded-tl-sm px-4 py-2 text-sm text-gray-400 italic">
                  Thinking…
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Error banner */}
          {errorMsg && (
            <div className="flex items-center justify-between gap-2 bg-yellow-50 border border-yellow-200 rounded px-3 py-2 text-sm text-yellow-800">
              <span>{errorMsg}</span>
              <button
                type="button"
                aria-label="Dismiss error"
                onClick={() => setErrorMsg(null)}
                className="text-yellow-500 hover:text-yellow-700 font-bold"
              >
                ✕
              </button>
            </div>
          )}

          {/* Input */}
          <form onSubmit={handleAiSubmit} className="flex gap-2">
            <input
              type="text"
              value={aiInput}
              onChange={(e) => setAiInput(e.target.value)}
              placeholder="Ask about your prints, projects, or filament…"
              className="flex-1 border rounded px-3 py-2 text-sm"
              disabled={aiLoading}
            />
            <button
              type="submit"
              disabled={aiLoading || !aiInput.trim()}
              className="px-4 py-2 bg-gray-700 text-white rounded text-sm hover:bg-gray-800 disabled:opacity-50"
            >
              {aiLoading ? '…' : 'Ask'}
            </button>
          </form>
        </div>
      </section>
    </div>
  )
}
