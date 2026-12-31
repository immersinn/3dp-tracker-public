import { useState, useEffect, useCallback, useRef } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import {
  type BuildPlanPartSummary,
  type BuildPlanSummary,
  type Edge,
  Node,
  type NodeType,
  SubGraph,
  createBuildPart,
  createEdge,
  createPlannedBoard,
  deleteEdge,
  deleteNode,
  deleteProject,
  getEdges,
  getLineage,
  getNodes,
  getProject,
  getProjectBuildPlan,
  getProjectStatuses,
  getTags,
  ProjectStatusOption,
  swapPlannedBoardOrder,
  updateNode,
} from '../api/client'
import NodeCard from '../components/NodeCard'
import MetaForm from '../components/MetaForm'
import LineageGraph from '../components/LineageGraph'
import TagInput from '../components/TagInput'
import FileBrowseField from '../components/FileBrowseField'
import { useFileBrowseRegister } from '../hooks/useFileBrowseRegister'
import { useToast } from '../hooks/useToast'

const STATUS_BADGE: Record<string, string> = {
  planned: 'bg-gray-100 text-gray-700',
  in_progress: 'bg-indigo-100 text-indigo-700',
  blocked: 'bg-red-100 text-red-700',
  paused: 'bg-yellow-100 text-yellow-700',
  complete: 'bg-green-100 text-green-700',
}

const NODES_PAGE_SIZE = 1000

async function getAllNodes(type?: NodeType): Promise<Node[]> {
  const nodes: Node[] = []
  let offset = 0

  for (;;) {
    const page = await getNodes(type, NODES_PAGE_SIZE, offset)
    nodes.push(...page)
    if (page.length < NODES_PAGE_SIZE) return nodes
    offset += page.length
  }
}

export default function ProjectDetail() {
  const showToast = useToast()
  const navigate = useNavigate()
  const { id } = useParams<{ id: string }>()
  const [project, setProject] = useState<Node | null>(null)
  const [linked, setLinked] = useState<Node[]>([])
  const [editMeta, setEditMeta] = useState<Record<string, unknown> | null>(null)
  const [editLabel, setEditLabel] = useState('')
  const [editTags, setEditTags] = useState<string[]>([])
  const [existingTags, setExistingTags] = useState<string[]>([])
  const [statusOptions, setStatusOptions] = useState<ProjectStatusOption[]>([])
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)
  const [showBuildPlanDeleteWarning, setShowBuildPlanDeleteWarning] = useState(false)
  const [lineage, setLineage] = useState<SubGraph>({ nodes: [], edges: [] })
  const [selectedLineageNode, setSelectedLineageNode] = useState<Node | null>(null)
  const [buildPlan, setBuildPlan] = useState<BuildPlanSummary | null>(null)
  const [slicedFiles, setSlicedFiles] = useState<Node[]>([])
  const [gcodeFiles, setGcodeFiles] = useState<Node[]>([])
  const [referenceEdgesByPart, setReferenceEdgesByPart] = useState<
    Record<string, Edge[]>
  >({})
  const [showPartForm, setShowPartForm] = useState(false)
  const [newPartLabel, setNewPartLabel] = useState('')
  const [newPartDescription, setNewPartDescription] = useState('')
  const [newPartNotes, setNewPartNotes] = useState('')
  const [activeBoardPartId, setActiveBoardPartId] = useState<string | null>(null)
  const [newBoardGCodeFileId, setNewBoardGCodeFileId] = useState('')
  const [newBoardMasterSlicedFileId, setNewBoardMasterSlicedFileId] = useState('')
  const [newBoardNotes, setNewBoardNotes] = useState('')
  const [activeReferencePartId, setActiveReferencePartId] = useState<string | null>(
    null,
  )
  const [newReferenceSlicedFileId, setNewReferenceSlicedFileId] = useState('')
  const [submittingReferencePartIds, setSubmittingReferencePartIds] = useState(
    () => new Set<string>(),
  )
  const referenceSubmissions = useRef(new Set<string>())
  const loadSlicedFiles = useCallback(
    () => getAllNodes('SlicedFile').then((files) => files.sort((a, b) => a.label.localeCompare(b.label))),
    [],
  )
  const loadGcodeFiles = useCallback(
    () => getAllNodes('GCodeFile').then((files) => files.sort((a, b) => a.label.localeCompare(b.label))),
    [],
  )

  const {
    browseState: boardBrowseState,
    fileInputRef: boardFileInputRef,
    handleBrowse: handleBoardBrowse,
    handleRegister: handleRegisterBoardGCodeFile,
    reset: resetBoardBrowseState,
  } = useFileBrowseRegister({
    nodeType: 'GCodeFile',
    nodes: gcodeFiles,
    onNodesChange: setGcodeFiles,
    refreshNodes: loadGcodeFiles,
    onSelect: setNewBoardGCodeFileId,
    onError: (message) => showToast(message, 'error'),
  })

  const {
    browseState: referenceBrowseState,
    fileInputRef: referenceFileInputRef,
    handleBrowse: handleReferenceBrowse,
    handleRegister: handleRegisterReferenceSlicedFile,
    reset: resetReferenceBrowseState,
  } = useFileBrowseRegister({
    nodeType: 'SlicedFile',
    nodes: slicedFiles,
    onNodesChange: setSlicedFiles,
    refreshNodes: loadSlicedFiles,
    onSelect: setNewReferenceSlicedFileId,
    onError: (message) => showToast(message, 'error'),
  })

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
    if (!id) return
    try {
      const [p, es, plan, sliced, gcode, allEdges, nodes] = await Promise.all([
        getProject(id),
        getEdges(id),
        getProjectBuildPlan(id),
        loadSlicedFiles(),
        loadGcodeFiles(),
        getEdges(),
        getAllNodes(),
      ])
      setProject(p)
      setBuildPlan(plan)
      setSlicedFiles(sliced)
      setGcodeFiles(gcode)
      const referenceEdgeEntries = plan.parts.map(
        (part) =>
          [
            part.part_id,
            allEdges.filter(
              (edge) =>
                edge.edge_type === 'REFERENCES' && edge.from_id === part.part_id,
            ),
          ] as const,
      )
      setReferenceEdgesByPart(Object.fromEntries(referenceEdgeEntries))
      const nodesById = new Map(nodes.map((node) => [node.id, node]))
      setLinked(
        es
          .map((edge) => nodesById.get(edge.to_id))
          .filter((node): node is Node => Boolean(node)),
      )
    } catch {
      showToast('Failed to load project', 'error')
    }
  }, [id, loadGcodeFiles, loadSlicedFiles, showToast])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    setEditMeta(null)
    setEditLabel('')
    setEditTags([])
    setShowDeleteConfirm(false)
    setShowBuildPlanDeleteWarning(false)
    setSelectedLineageNode(null)
    setLineage({ nodes: [], edges: [] })
    setBuildPlan(null)
    setShowPartForm(false)
    setNewPartLabel('')
    setNewPartDescription('')
    setNewPartNotes('')
    setActiveBoardPartId(null)
    setNewBoardGCodeFileId('')
    setNewBoardMasterSlicedFileId('')
    setNewBoardNotes('')
    setActiveReferencePartId(null)
    setNewReferenceSlicedFileId('')
    setSubmittingReferencePartIds(new Set())
    referenceSubmissions.current.clear()
  }, [id])

  useEffect(() => {
    if (!id) return
    getLineage(id, 5)
      .then(setLineage)
      .catch(() => showToast('Failed to load lineage', 'error'))
  }, [id, showToast])

  function openEdit() {
    if (!project) return
    setEditLabel(project.label)
    setEditTags([...project.tags])
    setEditMeta({ ...project.meta })
  }

  function cancelEdit() {
    setEditMeta(null)
    setEditLabel('')
    setEditTags([])
  }

  function resetPartForm() {
    setShowPartForm(false)
    setNewPartLabel('')
    setNewPartDescription('')
    setNewPartNotes('')
  }

  function resetBoardForm() {
    setActiveBoardPartId(null)
    setNewBoardGCodeFileId('')
    setNewBoardMasterSlicedFileId('')
    setNewBoardNotes('')
    resetBoardBrowseState()
  }

  function resetReferenceForm() {
    setActiveReferencePartId(null)
    setNewReferenceSlicedFileId('')
    resetReferenceBrowseState()
  }

  async function handleSave() {
    if (!id || !editMeta) return
    const trimmed = editLabel.trim()
    if (!trimmed) {
      showToast('Project name cannot be empty', 'error')
      return
    }
    try {
      await updateNode(id, { label: trimmed, meta: editMeta, tags: editTags })
      setEditMeta(null)
      setEditLabel('')
      setEditTags([])
      load()
    } catch {
      showToast('Failed to save project', 'error')
    }
  }

  async function handleDelete(cascadeBuildPlan = false) {
    if (!id) return
    try {
      if (cascadeBuildPlan) {
        await deleteProject(id, true)
      } else {
        await deleteProject(id)
      }
      navigate('/projects')
    } catch {
      showToast('Failed to delete project', 'error')
    }
  }

  async function handleCreatePart() {
    if (!id) return
    const trimmed = newPartLabel.trim()
    if (!trimmed) {
      showToast('Part name is required', 'error')
      return
    }
    try {
      await createBuildPart(id, {
        label: trimmed,
        meta: { description: newPartDescription, notes: newPartNotes },
      })
      resetPartForm()
      await load()
    } catch {
      showToast('Failed to create build part', 'error')
    }
  }

  async function handleDeletePart(partId: string) {
    try {
      await deleteNode(partId)
      await load()
    } catch {
      showToast('Failed to delete build part', 'error')
    }
  }

  function nextBoardSequence(part: BuildPlanPartSummary): number {
    return part.boards.reduce((max, board) => Math.max(max, board.sequence), 0) + 1
  }

  async function handleAddBoard(part: BuildPlanPartSummary) {
    if (part.sliced_file_references.length === 0) {
      showToast('Add a 3mf master reference before adding a board', 'error')
      return
    }
    const gcodeFile = gcodeFiles.find((node) => node.id === newBoardGCodeFileId)
    if (!gcodeFile) {
      showToast('Select a GCode output first', 'error')
      return
    }
    if (
      part.sliced_file_references.length > 1 &&
      !part.sliced_file_references.some(
        (reference) => reference.id === newBoardMasterSlicedFileId,
      )
    ) {
      showToast('Select the producing 3mf master', 'error')
      return
    }
    const nextSequence = nextBoardSequence(part)
    try {
      await createPlannedBoard(part.part_id, {
        target_gcode_file_id: gcodeFile.id,
        ...(part.sliced_file_references.length > 1
          ? { source_sliced_file_id: newBoardMasterSlicedFileId }
          : {}),
        sequence: nextSequence,
        label: gcodeFile.label,
        meta: { notes: newBoardNotes },
      })
      resetBoardForm()
      await load()
    } catch {
      showToast('Failed to add planned board', 'error')
    }
  }

  async function handleDeleteBoard(boardId: string) {
    try {
      await deleteNode(boardId)
      await load()
    } catch {
      showToast('Failed to delete planned board', 'error')
    }
  }

  async function handleAddReference(part: BuildPlanPartSummary) {
    const slicedFile = slicedFiles.find((node) => node.id === newReferenceSlicedFileId)
    if (!slicedFile) {
      showToast('Select a 3mf master first', 'error')
      return
    }
    if (
      part.sliced_file_references.some((reference) => reference.id === slicedFile.id)
    ) {
      showToast('This 3mf master is already referenced by the part', 'error')
      return
    }
    if (referenceSubmissions.current.has(part.part_id)) return

    referenceSubmissions.current.add(part.part_id)
    setSubmittingReferencePartIds((partIds) => new Set(partIds).add(part.part_id))
    try {
      await createEdge({
        from_id: part.part_id,
        to_id: slicedFile.id,
        edge_type: 'REFERENCES',
      })
      resetReferenceForm()
      await load()
    } catch {
      showToast('Failed to reference 3mf master', 'error')
    } finally {
      referenceSubmissions.current.delete(part.part_id)
      setSubmittingReferencePartIds((partIds) => {
        const remainingPartIds = new Set(partIds)
        remainingPartIds.delete(part.part_id)
        return remainingPartIds
      })
    }
  }

  async function handleDeleteReference(edgeId: string) {
    try {
      await deleteEdge(edgeId)
      await load()
    } catch {
      showToast('Failed to remove 3mf master reference', 'error')
    }
  }

  async function swapBoardSequence(
    part: BuildPlanPartSummary,
    index: number,
    direction: -1 | 1,
  ) {
    const current = part.boards[index]
    const target = part.boards[index + direction]
    if (!current || !target) return
    try {
      await swapPlannedBoardOrder(part.part_id, current.board_id, target.board_id)
      await load()
    } catch {
      showToast('Failed to reorder boards', 'error')
      await load()
    }
  }

  if (!project) return <div className="p-6 text-gray-500">Loading…</div>

  const printerProjects = linked.filter((n) => n.type === 'PrinterProject')
  const sourceLinks = linked.filter((n) => n.type === 'SourceLink')
  const docs = linked.filter((n) => n.type === 'DocFile')

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <Link to="/projects" className="text-sm text-indigo-600 hover:underline">
        ← Projects
      </Link>
      <div className="flex items-center justify-between mt-2 mb-6">
        <h1 className="text-2xl font-bold text-indigo-700">{project.label}</h1>
        <button
          onClick={editMeta ? cancelEdit : openEdit}
          className="text-sm px-3 py-1.5 border rounded hover:bg-gray-50"
        >
          {editMeta ? 'Cancel' : 'Edit'}
        </button>
      </div>

      {!editMeta && (
        <div className="mb-6 space-y-2">
          {(project.meta.status as string | undefined) && (
            <span
              className={`inline-block text-xs font-medium px-2.5 py-0.5 rounded-full ${STATUS_BADGE[project.meta.status as string] ?? 'bg-gray-100 text-gray-700'}`}
            >
              {statusOptions.find((o) => o.value === project.meta.status)?.label ??
                (project.meta.status as string)}
            </span>
          )}
          {(project.meta.description as string | undefined) && (
            <p className="text-sm text-gray-700">
              {project.meta.description as string}
            </p>
          )}
          {project.tags.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {project.tags.map((t) => (
                <span
                  key={t}
                  className="px-1.5 py-0.5 text-xs bg-white border border-gray-300 rounded"
                >
                  {t}
                </span>
              ))}
            </div>
          )}
          {(project.meta.notes as string | undefined) && (
            <p className="text-xs text-gray-500 italic">
              {project.meta.notes as string}
            </p>
          )}
        </div>
      )}

      {editMeta && (
        <div className="border rounded-lg p-4 mb-6 bg-indigo-50 space-y-3">
          <h2 className="font-semibold text-indigo-700">Edit Project</h2>
          <div>
            <label
              htmlFor="edit-project-name"
              className="block text-xs text-gray-600 mb-0.5"
            >
              Name
            </label>
            <input
              id="edit-project-name"
              value={editLabel}
              onChange={(e) => setEditLabel(e.target.value)}
              className="w-full border rounded px-2 py-1 text-sm"
            />
          </div>
          <TagInput
            label="Tags"
            value={editTags}
            onChange={setEditTags}
            existingTags={existingTags}
          />
          <MetaForm
            nodeType="Project"
            meta={editMeta}
            onChange={setEditMeta}
            statusOptions={statusOptions}
          />
          <button
            onClick={handleSave}
            className="px-3 py-1.5 bg-indigo-600 text-white rounded text-sm"
          >
            Save
          </button>
        </div>
      )}

      <section className="mb-6 border rounded-lg bg-white p-4">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="font-semibold text-indigo-700">Build Plan</h2>
            <p className="text-sm text-gray-600 mt-1">
              Boards: {buildPlan?.complete_boards ?? 0} / {buildPlan?.total_boards ?? 0}{' '}
              complete
            </p>
            <p className="text-sm text-gray-600">
              Parts: {buildPlan?.complete_parts ?? 0} / {buildPlan?.total_parts ?? 0}{' '}
              complete
            </p>
          </div>
          <button
            onClick={() => setShowPartForm((value) => !value)}
            className="px-3 py-1.5 bg-indigo-600 text-white rounded text-sm"
          >
            {showPartForm ? 'Cancel' : '+ Add Build Part'}
          </button>
        </div>

        {showPartForm && (
          <div className="mt-4 border rounded-lg bg-indigo-50 p-3 space-y-3">
            <div>
              <label
                htmlFor="new-part-name"
                className="block text-xs text-gray-600 mb-0.5"
              >
                Part name *
              </label>
              <input
                id="new-part-name"
                value={newPartLabel}
                onChange={(e) => setNewPartLabel(e.target.value)}
                className="w-full border rounded px-2 py-1 text-sm"
                placeholder="e.g. Lid"
              />
            </div>
            <div>
              <label
                htmlFor="new-part-description"
                className="block text-xs text-gray-600 mb-0.5"
              >
                Description
              </label>
              <input
                id="new-part-description"
                value={newPartDescription}
                onChange={(e) => setNewPartDescription(e.target.value)}
                className="w-full border rounded px-2 py-1 text-sm"
              />
            </div>
            <div>
              <label
                htmlFor="new-part-notes"
                className="block text-xs text-gray-600 mb-0.5"
              >
                Notes
              </label>
              <textarea
                id="new-part-notes"
                value={newPartNotes}
                onChange={(e) => setNewPartNotes(e.target.value)}
                className="w-full border rounded px-2 py-1 text-sm"
                rows={2}
              />
            </div>
            <div className="flex gap-2">
              <button
                onClick={handleCreatePart}
                className="px-3 py-1.5 bg-indigo-600 text-white rounded text-sm"
              >
                Save part
              </button>
              <button
                onClick={resetPartForm}
                className="px-3 py-1.5 border rounded text-sm"
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        <div className="mt-4 space-y-4">
          {buildPlan?.parts.map((part) => (
            <div key={part.part_id} className="border rounded-lg p-4 bg-gray-50">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h3 className="font-semibold text-fuchsia-700">{part.part_label}</h3>
                  <p className="text-sm text-gray-600">
                    {part.complete_boards} / {part.total_boards} boards complete
                  </p>
                  {part.description && (
                    <p className="text-sm text-gray-600 mt-1">{part.description}</p>
                  )}
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      const opening = activeReferencePartId !== part.part_id
                      resetReferenceForm()
                      if (opening) setActiveReferencePartId(part.part_id)
                    }}
                    className="px-2 py-1 border rounded text-sm text-indigo-600"
                  >
                    {activeReferencePartId === part.part_id ? 'Cancel' : '+ Add master'}
                  </button>
                  <button
                    onClick={() => {
                      const opening = activeBoardPartId !== part.part_id
                      resetBoardForm()
                      if (opening) setActiveBoardPartId(part.part_id)
                    }}
                    className="px-2 py-1 border rounded text-sm text-indigo-600"
                  >
                    {activeBoardPartId === part.part_id ? 'Cancel' : '+ Add board'}
                  </button>
                  <button
                    onClick={() => handleDeletePart(part.part_id)}
                    className="px-2 py-1 border border-red-300 text-red-600 rounded text-sm"
                  >
                    Delete part
                  </button>
                </div>
              </div>

              {part.sliced_file_references.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {part.sliced_file_references.map((ref) => {
                    const edgeId = referenceEdgesByPart[part.part_id]?.find(
                      (e) => e.to_id === ref.id,
                    )?.id
                    return (
                      <span
                        key={ref.id}
                        className="inline-flex items-center gap-1 text-xs bg-fuchsia-50 text-fuchsia-700 px-2 py-0.5 rounded-full"
                      >
                        Master: {ref.label}
                        {edgeId && (
                          <button
                            type="button"
                            onClick={() => handleDeleteReference(edgeId)}
                            aria-label={`Remove master reference ${ref.label}`}
                            className="text-fuchsia-500 hover:text-fuchsia-800"
                          >
                            ×
                          </button>
                        )}
                      </span>
                    )
                  })}
                </div>
              )}

              {activeReferencePartId === part.part_id && (
                <div className="mt-3 border rounded bg-white p-3 space-y-3">
                  <FileBrowseField
                    id={`reference-select-${part.part_id}`}
                    label="3mf master"
                    accept=".3mf,.chitubox,.lys"
                    options={slicedFiles.filter(
                      (node) =>
                        !part.sliced_file_references.some(
                          (reference) => reference.id === node.id,
                        ),
                    )}
                    value={newReferenceSlicedFileId}
                    onChange={setNewReferenceSlicedFileId}
                    browseState={referenceBrowseState}
                    fileInputRef={referenceFileInputRef}
                    onBrowse={handleReferenceBrowse}
                    onRegister={handleRegisterReferenceSlicedFile}
                    registerLabel="Register as new SlicedFile"
                    placeholder="— select master —"
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => handleAddReference(part)}
                      disabled={submittingReferencePartIds.has(part.part_id)}
                      className="px-3 py-1.5 bg-indigo-600 text-white rounded text-sm"
                    >
                      Add master
                    </button>
                    <button
                      type="button"
                      onClick={resetReferenceForm}
                      aria-label="Cancel adding master"
                      className="px-3 py-1.5 border rounded text-sm"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}

              {activeBoardPartId === part.part_id && (
                <div className="mt-3 border rounded bg-white p-3 space-y-3">
                  {part.sliced_file_references.length === 0 ? (
                    <p className="text-sm text-red-700">
                      Add a 3mf master reference to this part before adding a board.
                    </p>
                  ) : (
                    <>
                      <FileBrowseField
                        id={`board-select-${part.part_id}`}
                        label="GCode output *"
                        accept=".gcode"
                        options={gcodeFiles}
                        value={newBoardGCodeFileId}
                        onChange={setNewBoardGCodeFileId}
                        browseState={boardBrowseState}
                        fileInputRef={boardFileInputRef}
                        onBrowse={handleBoardBrowse}
                        onRegister={handleRegisterBoardGCodeFile}
                        registerLabel="Register as new GCodeFile"
                        placeholder="— select GCode output —"
                        required
                      />
                      {part.sliced_file_references.length === 1 ? (
                        <p className="text-xs text-gray-500">
                          Producing 3mf master: {part.sliced_file_references[0].label}
                        </p>
                      ) : (
                        <label className="block text-xs text-gray-600">
                          Producing 3mf master *
                          <select
                            value={newBoardMasterSlicedFileId}
                            onChange={(event) =>
                              setNewBoardMasterSlicedFileId(event.target.value)
                            }
                            className="mt-0.5 w-full border rounded px-2 py-1 text-sm"
                            required
                          >
                            <option value="">— select master —</option>
                            {part.sliced_file_references.map((reference) => (
                              <option key={reference.id} value={reference.id}>
                                {reference.label}
                              </option>
                            ))}
                          </select>
                        </label>
                      )}
                    </>
                  )}
                  <div>
                    <label
                      htmlFor={`new-board-notes-${part.part_id}`}
                      className="block text-xs text-gray-600 mb-0.5"
                    >
                      Notes
                    </label>
                    <textarea
                      id={`new-board-notes-${part.part_id}`}
                      value={newBoardNotes}
                      onChange={(e) => setNewBoardNotes(e.target.value)}
                      className="w-full border rounded px-2 py-1 text-sm"
                      rows={2}
                    />
                  </div>
                  <p className="text-xs text-gray-500">
                    Sequence will be set to {nextBoardSequence(part)}.
                  </p>
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleAddBoard(part)}
                      disabled={part.sliced_file_references.length === 0}
                      className="px-3 py-1.5 bg-indigo-600 text-white rounded text-sm"
                    >
                      Add board
                    </button>
                    <button
                      onClick={resetBoardForm}
                      className="px-3 py-1.5 border rounded text-sm"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}

              <div className="mt-4 space-y-2">
                {part.boards.map((board, index) => (
                  <div
                    key={board.board_id}
                    className="border rounded-lg bg-white px-3 py-2 flex items-start justify-between gap-4"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex min-w-0 items-start gap-2">
                        <span className="shrink-0 text-xs font-mono text-gray-500">
                          {board.sequence}.
                        </span>
                        <span className="min-w-0 break-all font-medium text-gray-800">
                          {board.board_label}
                        </span>
                        <span
                          className={`shrink-0 text-xs px-2 py-0.5 rounded-full ${
                            board.completed
                              ? 'bg-green-100 text-green-700'
                              : 'bg-yellow-100 text-yellow-800'
                          }`}
                        >
                          {board.completed ? 'Done' : 'Pending'}
                        </span>
                      </div>
                      {board.gcode_file_label && (
                        <p className="min-w-0 break-all text-xs text-gray-500 mt-1">
                          GCode output: {board.gcode_file_label}
                        </p>
                      )}
                      {board.successful_print_label && (
                        <p className="text-xs text-green-700 mt-1">
                          Completed by {board.successful_print_label}
                        </p>
                      )}
                      {board.notes && (
                        <p className="text-xs text-gray-500 mt-1">{board.notes}</p>
                      )}
                    </div>
                    <div className="flex shrink-0 gap-2 items-center">
                      <button
                        type="button"
                        onClick={() => swapBoardSequence(part, index, -1)}
                        disabled={index === 0}
                        aria-label="Move board up"
                        className="px-2 py-1 border rounded text-xs disabled:opacity-40"
                      >
                        ↑
                      </button>
                      <button
                        type="button"
                        onClick={() => swapBoardSequence(part, index, 1)}
                        disabled={index === part.boards.length - 1}
                        aria-label="Move board down"
                        className="px-2 py-1 border rounded text-xs disabled:opacity-40"
                      >
                        ↓
                      </button>
                      {!board.completed && (
                        <Link
                          to={`/prints?plannedBoardId=${board.board_id}`}
                          className="px-2 py-1 bg-red-600 text-white rounded text-xs"
                        >
                          Log print
                        </Link>
                      )}
                      <button
                        onClick={() => handleDeleteBoard(board.board_id)}
                        className="px-2 py-1 border border-red-300 text-red-600 rounded text-xs"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                ))}
                {part.boards.length === 0 && (
                  <p className="text-sm text-gray-500">
                    No boards planned for this part yet.
                  </p>
                )}
              </div>
            </div>
          ))}
          {buildPlan && buildPlan.parts.length === 0 && (
            <p className="text-sm text-gray-500">
              No build parts yet — add one to start the plan.
            </p>
          )}
        </div>
      </section>

      {printerProjects.length > 0 && (
        <section className="mb-6">
          <h2 className="font-semibold text-purple-700 mb-2">Printer Projects</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            {printerProjects.map((n) => (
              <Link key={n.id} to={`/lineage/${n.id}`}>
                <NodeCard node={n} edges={[]} onRefresh={load} />
              </Link>
            ))}
          </div>
        </section>
      )}

      {sourceLinks.length > 0 && (
        <section className="mb-6">
          <h2 className="font-semibold text-blue-700 mb-2">Source Links</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            {sourceLinks.map((n) => (
              <NodeCard key={n.id} node={n} edges={[]} onRefresh={load} />
            ))}
          </div>
        </section>
      )}

      {docs.length > 0 && (
        <section className="mb-6">
          <h2 className="font-semibold text-gray-700 mb-2">Documents</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            {docs.map((n) => (
              <NodeCard key={n.id} node={n} edges={[]} onRefresh={load} />
            ))}
          </div>
        </section>
      )}

      {lineage.nodes.length > 1 && (
        <section className="mb-6">
          <h2 className="font-semibold text-gray-700 mb-2">Lineage</h2>
          <div className="border rounded-lg overflow-hidden">
            <LineageGraph
              subgraph={lineage}
              allNodes={lineage.nodes}
              onNodeClick={setSelectedLineageNode}
            />
          </div>
          {selectedLineageNode && (
            <div className="mt-3">
              <NodeCard node={selectedLineageNode} edges={[]} />
            </div>
          )}
        </section>
      )}

      <div className="mt-8 border-t pt-6">
        {!showDeleteConfirm ? (
          <button
            onClick={() => setShowDeleteConfirm(true)}
            className="text-sm px-3 py-1.5 border border-red-400 text-red-600 rounded hover:bg-red-50"
          >
            Delete project
          </button>
        ) : !showBuildPlanDeleteWarning ? (
          <div className="flex items-center gap-3">
            <p className="text-sm text-gray-700">
              Delete this project? This cannot be undone.
            </p>
            <button
              onClick={() => {
                if ((buildPlan?.parts.length ?? 0) > 0) {
                  setShowBuildPlanDeleteWarning(true)
                  return
                }
                handleDelete()
              }}
              className="text-sm px-3 py-1.5 bg-red-600 text-white rounded hover:bg-red-700"
            >
              Confirm
            </button>
            <button
              onClick={() => setShowDeleteConfirm(false)}
              className="text-sm px-3 py-1.5 border rounded hover:bg-gray-50"
            >
              Cancel
            </button>
          </div>
        ) : (
          <div className="space-y-3 border border-red-300 rounded bg-red-50 p-3">
            <p className="text-sm text-red-800">
              This project has a build plan. Deleting it will permanently remove all
              build parts and planned boards.
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => handleDelete(true)}
                className="text-sm px-3 py-1.5 bg-red-600 text-white rounded hover:bg-red-700"
              >
                Delete project and build plan
              </button>
              <button
                onClick={() => setShowBuildPlanDeleteWarning(false)}
                className="text-sm px-3 py-1.5 border rounded hover:bg-gray-50"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
