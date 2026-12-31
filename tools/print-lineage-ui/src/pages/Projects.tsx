import { useState, useEffect, useCallback, type FormEvent } from 'react'
import {
  Node,
  getProjects,
  createNode,
  getEdges,
  Edge,
  getProjectStatuses,
  ProjectStatusOption,
  getTags,
} from '../api/client'
import NodeCard from '../components/NodeCard'
import MetaForm from '../components/MetaForm'
import TagInput from '../components/TagInput'
import { Link } from 'react-router-dom'
import { useToast } from '../hooks/useToast'

const STATUS_COLORS: Record<string, string> = {
  planned: 'bg-gray-100 border-gray-400',
  in_progress: 'bg-indigo-100 border-indigo-400',
  blocked: 'bg-red-100 border-red-400',
  paused: 'bg-yellow-100 border-yellow-400',
  complete: 'bg-green-100 border-green-400',
}

function projectStatusColor(meta: Record<string, unknown>): string | undefined {
  const s = meta.status as string | undefined
  return s ? STATUS_COLORS[s] : undefined
}

export default function Projects() {
  const showToast = useToast()
  const [projects, setProjects] = useState<Node[]>([])
  const [showForm, setShowForm] = useState(false)
  const [label, setLabel] = useState('')
  const [tags, setTags] = useState<string[]>([])
  const [existingTags, setExistingTags] = useState<string[]>([])
  const [meta, setMeta] = useState<Record<string, unknown>>({})
  const [edgeMap, setEdgeMap] = useState<Record<string, Edge[]>>({})
  const [statusOptions, setStatusOptions] = useState<ProjectStatusOption[]>([])

  useEffect(() => {
    getProjectStatuses()
      .then(setStatusOptions)
      .catch(() => showToast('Failed to load project statuses', 'error'))
  }, [showToast])

  useEffect(() => {
    getTags()
      .then(setExistingTags)
      .catch(() => showToast('Failed to load tags', 'error'))
  }, [showToast])

  const load = useCallback(async () => {
    try {
      const ps = await getProjects()
      setProjects(ps)
      const edgesById: Record<string, Edge[]> = {}
      for (const p of ps) {
        edgesById[p.id] = await getEdges(p.id)
      }
      setEdgeMap(edgesById)
    } catch {
      showToast('Failed to load projects', 'error')
    }
  }, [showToast])

  useEffect(() => {
    load()
  }, [load])

  async function handleCreate(e: FormEvent) {
    e.preventDefault()
    await createNode({
      type: 'Project',
      label,
      tags,
      meta,
    })
    setLabel('')
    setTags([])
    setMeta({})
    setShowForm(false)
    load()
  }

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-indigo-700">Projects</h1>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-indigo-600 text-white rounded hover:bg-indigo-700 text-sm"
        >
          + New Project
        </button>
      </div>

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="border rounded-lg p-4 mb-6 bg-indigo-50 space-y-3"
        >
          <h2 className="font-semibold text-indigo-700">Create Project</h2>
          <div>
            <label
              htmlFor="create-project-name"
              className="block text-xs text-gray-600 mb-0.5"
            >
              Name *
            </label>
            <input
              id="create-project-name"
              required
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              className="w-full border rounded px-2 py-1 text-sm"
              placeholder="e.g. Hydroponic Tower v1"
            />
          </div>
          <div>
            <TagInput
              label="Tags"
              value={tags}
              onChange={setTags}
              existingTags={existingTags}
            />
          </div>
          <MetaForm
            nodeType="Project"
            meta={meta}
            onChange={setMeta}
            statusOptions={statusOptions}
          />
          <div className="flex gap-2">
            <button
              type="submit"
              className="px-3 py-1.5 bg-indigo-600 text-white rounded text-sm"
            >
              Create
            </button>
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="px-3 py-1.5 border rounded text-sm"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {projects.map((p) => (
          <Link key={p.id} to={`/projects/${p.id}`} className="block">
            <NodeCard
              node={p}
              edges={edgeMap[p.id] ?? []}
              onRefresh={load}
              statusColor={projectStatusColor(p.meta)}
            />
          </Link>
        ))}
        {projects.length === 0 && (
          <p className="text-gray-400 col-span-2 text-center py-12">
            No projects yet — create one above.
          </p>
        )}
      </div>
    </div>
  )
}
