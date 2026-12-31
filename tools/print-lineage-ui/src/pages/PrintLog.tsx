import { useState, useEffect, useCallback, useRef, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  type PlannedBoardLogContext,
  type Edge,
  type Node,
  createEdge,
  createNode,
  deleteEdge,
  getEdges,
  getNodes,
  getPlannedBoardLogContext,
  getProjects,
  updateNode,
  updatePrintExecution,
} from '../api/client'
import FileBrowseField from '../components/FileBrowseField'
import { useFileBrowseRegister } from '../hooks/useFileBrowseRegister'
import { log } from '../lib/logger'
import { useToast } from '../hooks/useToast'

const NODES_PAGE_SIZE = 1000

async function getAllNodes(type: Node['type']): Promise<Node[]> {
  const nodes: Node[] = []
  let offset = 0

  for (;;) {
    const page = await getNodes(type, NODES_PAGE_SIZE, offset)
    nodes.push(...page)
    if (page.length < NODES_PAGE_SIZE) return nodes
    offset += page.length
  }
}

function hMToSeconds(h: string, m: string): number | null {
  const hours = parseInt(h || '0', 10)
  const minutes = parseInt(m || '0', 10)
  if (isNaN(hours) && isNaN(minutes)) return null
  const total = (isNaN(hours) ? 0 : hours) * 3600 + (isNaN(minutes) ? 0 : minutes) * 60
  return total > 0 ? total : null
}

function secondsToHM(seconds: number | null | undefined) {
  if (seconds == null || seconds <= 0) return { h: '', m: '' }
  return {
    h: String(Math.floor(seconds / 3600)),
    m: String(Math.floor((seconds % 3600) / 60)),
  }
}

function formatSpoolLabel(spool: Node) {
  const spoolIndex = spool.meta.spool_index
  return typeof spoolIndex === 'number' &&
    Number.isInteger(spoolIndex) &&
    spoolIndex > 0
    ? `${spool.label} #${spoolIndex}`
    : spool.label
}

function makeDefaultForm() {
  return {
    label: '',
    plannedBoardId: '',
    gcodeFileId: '',
    projectId: '',
    date: new Date().toISOString().slice(0, 10),
    result: 'success',
    printer: '',
    actual_h: '',
    actual_m: '',
    planned_h: '',
    planned_m: '',
    notes: '',
  }
}

export default function PrintLog() {
  const showToast = useToast()
  const location = useLocation()
  const navigate = useNavigate()
  const [prints, setPrints] = useState<Node[]>([])
  const [plannedBoards, setPlannedBoards] = useState<Node[]>([])
  const [slicedFiles, setSlicedFiles] = useState<Node[]>([])
  const [gcodes, setGcodes] = useState<Node[]>([])
  const [spools, setSpools] = useState<Node[]>([])
  const [projects, setProjects] = useState<Node[]>([])
  const [edges, setEdges] = useState<Edge[]>([])
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(makeDefaultForm)
  const [spoolIds, setSpoolIds] = useState<string[]>([])
  const [showNewSpool, setShowNewSpool] = useState(false)
  const [newSpool, setNewSpool] = useState({ brand: '', material: '', color: '' })
  const [plannedBoardContext, setPlannedBoardContext] =
    useState<PlannedBoardLogContext | null>(null)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editingMeta, setEditingMeta] = useState<Record<string, unknown> | null>(null)
  const [editingProjectEdgeId, setEditingProjectEdgeId] = useState<string | null>(null)
  const [editingPlanEdgeId, setEditingPlanEdgeId] = useState<string | null>(null)
  const [editingSpoolEdges, setEditingSpoolEdges] = useState<Edge[]>([])
  const [timeError, setTimeError] = useState<string | null>(null)
  const [missingAssociations, setMissingAssociations] = useState<string[] | null>(null)
  const editingIdRef = useRef<string | null>(null)

  useEffect(() => {
    editingIdRef.current = editingId
  }, [editingId])

  const loadGCodeFiles = useCallback(() => getAllNodes('GCodeFile'), [])

  const {
    browseState: gcodeBrowseState,
    fileInputRef: gcodeFileInputRef,
    handleBrowse: handleGCodeBrowse,
    handleRegister: handleRegisterGCode,
    reset: resetGCodeBrowse,
  } = useFileBrowseRegister({
    nodeType: 'GCodeFile',
    nodes: gcodes,
    onNodesChange: setGcodes,
    refreshNodes: loadGCodeFiles,
    onSelect: (gcodeFileId) => setForm((current) => ({ ...current, gcodeFileId })),
    onError: (message) => showToast(message, 'error'),
  })

  const load = useCallback(async () => {
    try {
      const [ps, planned, sliced, gcode, spool, project, fetchedEdges] =
        await Promise.all([
          getNodes('Print'),
          getNodes('PlannedBoard'),
          getAllNodes('SlicedFile'),
          loadGCodeFiles(),
          getNodes('FilamentSpool'),
          getProjects(),
          getEdges(),
        ])
      setPrints(ps)
      setPlannedBoards(planned)
      setSlicedFiles(sliced)
      setGcodes(gcode)
      setSpools(spool)
      setProjects(project)
      setEdges(fetchedEdges)
    } catch (error) {
      log.error('[PrintLog]', 'failed to load print log data', error)
      showToast('Failed to load print log data', 'error')
    }
  }, [loadGCodeFiles, showToast])

  useEffect(() => {
    load()
  }, [load])

  function resetForm() {
    setShowForm(false)
    setForm(makeDefaultForm())
    setSpoolIds([])
    setShowNewSpool(false)
    setNewSpool({ brand: '', material: '', color: '' })
    setPlannedBoardContext(null)
    setEditingId(null)
    setEditingMeta(null)
    setEditingProjectEdgeId(null)
    setEditingPlanEdgeId(null)
    setEditingSpoolEdges([])
    setTimeError(null)
    setMissingAssociations(null)
    resetGCodeBrowse()
  }

  function openCreate() {
    resetForm()
    setShowForm(true)
  }

  async function handleAddSpool() {
    const { brand, material, color } = newSpool
    const label = [brand, material, color].filter(Boolean).join(' ') || 'New Spool'
    try {
      const spool = await createNode({
        type: 'FilamentSpool',
        label,
        meta: { brand, material, color },
      })
      setSpools(await getNodes('FilamentSpool'))
      setSpoolIds((ids) => [...ids, spool.id])
      setNewSpool({ brand: '', material: '', color: '' })
      setShowNewSpool(false)
    } catch {
      showToast('Failed to add spool', 'error')
    }
  }

  function openEdit(print: Node) {
    const printEdge = edges.find(
      (edge) => edge.edge_type === 'PRINTED_AS' && edge.to_id === print.id,
    )
    const projectEdge = edges.find(
      (edge) => edge.edge_type === 'PART_OF' && edge.from_id === print.id,
    )
    const planEdge = edges.find(
      (edge) => edge.edge_type === 'SATISFIES_PLAN' && edge.from_id === print.id,
    )
    const spoolEdges = edges
      .filter((edge) => edge.edge_type === 'USED_SPOOL' && edge.from_id === print.id)
      .sort((a, b) => Number(a.props.sequence ?? 0) - Number(b.props.sequence ?? 0))
    const actual = secondsToHM(Number(print.meta.actual_time_s) || null)
    const planned = secondsToHM(Number(print.meta.planned_time_s) || null)
    const plannedTargetGCodeFileId = planEdge
      ? (edges.find(
          (edge) => edge.edge_type === 'TARGETS' && edge.from_id === planEdge.to_id,
        )?.to_id ?? '')
      : ''
    const gcodeFileId =
      printEdge?.from_id ??
      (print.meta.result === 'success' ? plannedTargetGCodeFileId : '')
    setEditingId(print.id)
    setEditingMeta({ ...print.meta })
    setEditingProjectEdgeId(projectEdge?.id ?? null)
    setEditingPlanEdgeId(planEdge?.id ?? null)
    setEditingSpoolEdges(spoolEdges)
    setSpoolIds(spoolEdges.map((edge) => edge.to_id))
    setForm({
      label: print.label,
      plannedBoardId: planEdge?.to_id ?? '',
      gcodeFileId,
      projectId: projectEdge?.to_id ?? '',
      date: String(print.meta.date ?? new Date().toISOString().slice(0, 10)),
      result: String(print.meta.result ?? 'success'),
      printer: String(print.meta.printer ?? ''),
      actual_h: actual.h,
      actual_m: actual.m,
      planned_h: planned.h,
      planned_m: planned.m,
      notes: String(print.meta.notes ?? ''),
    })
    if (planEdge?.to_id) {
      const board = plannedBoards.find((item) => item.id === planEdge.to_id)
      setPlannedBoardContext({
        planned_board_id: planEdge.to_id,
        planned_board_label: board?.label ?? 'Planned board',
        project_id: projectEdge?.to_id ?? null,
        project_label:
          projects.find((item) => item.id === projectEdge?.to_id)?.label ?? null,
        build_part_id: null,
        build_part_label: null,
        gcode_file_id: plannedTargetGCodeFileId || null,
        gcode_file_label:
          gcodes.find((item) => item.id === plannedTargetGCodeFileId)?.label ?? null,
        gcode_file_path:
          gcodes.find((item) => item.id === plannedTargetGCodeFileId)?.path ?? null,
      })
    } else {
      setPlannedBoardContext(null)
    }
    setTimeError(null)
    setMissingAssociations(null)
    resetGCodeBrowse()
    setShowForm(true)
  }

  useEffect(() => {
    if (editingId) return
    const plannedBoardId = new URLSearchParams(location.search).get('plannedBoardId')
    if (!plannedBoardId) {
      setPlannedBoardContext(null)
      setForm((current) =>
        current.plannedBoardId
          ? { ...current, plannedBoardId: '', gcodeFileId: '' }
          : current,
      )
      return
    }
    let cancelled = false
    getPlannedBoardLogContext(plannedBoardId)
      .then((context) => {
        if (cancelled || editingIdRef.current) return
        setPlannedBoardContext(context)
        setForm({
          ...makeDefaultForm(),
          plannedBoardId: context.planned_board_id,
          projectId: context.project_id ?? '',
          gcodeFileId: context.gcode_file_id ?? '',
        })
        setShowForm(true)
      })
      .catch(() => {
        if (!cancelled) showToast('Failed to load planned board context', 'error')
      })
    return () => {
      cancelled = true
    }
  }, [editingId, location.search, showToast])

  async function performSave() {
    if (hasInvalidSuccessfulPlannedGCode) {
      showToast(
        'Successful planned prints must use the PlannedBoard GCode target.',
        'error',
      )
      return
    }
    const actualTime = hMToSeconds(form.actual_h, form.actual_m)
    const plannedTime = hMToSeconds(form.planned_h, form.planned_m)
    const meta = editingId && editingMeta ? { ...editingMeta } : {}
    Object.assign(meta, {
      date: form.date,
      result: form.result,
      notes: form.notes,
      printer: form.printer,
      actual_time_s: actualTime,
      planned_time_s: plannedTime,
    })
    const label = form.label || `Print ${form.date}`
    const contextualProjectId = editingId ? null : plannedBoardContext?.project_id
    try {
      if (editingId) {
        if (form.gcodeFileId) {
          await updatePrintExecution(editingId, {
            gcode_file_id: form.gcodeFileId,
            label,
            meta,
          })
        } else {
          await updateNode(editingId, { label, meta })
        }
        await replaceAssociation(
          editingProjectEdgeId,
          form.projectId,
          'PART_OF',
          editingId,
        )
        await replaceAssociation(
          editingPlanEdgeId,
          form.plannedBoardId,
          'SATISFIES_PLAN',
          editingId,
        )
        await replaceSpools(editingId)
      } else {
        const node = await createNode({ type: 'Print', label, meta })
        if (form.gcodeFileId)
          await createEdge({
            from_id: form.gcodeFileId,
            to_id: node.id,
            edge_type: 'PRINTED_AS',
          })
        if (form.projectId)
          await createEdge({
            from_id: node.id,
            to_id: form.projectId,
            edge_type: 'PART_OF',
          })
        if (form.plannedBoardId)
          await createEdge({
            from_id: node.id,
            to_id: form.plannedBoardId,
            edge_type: 'SATISFIES_PLAN',
          })
        for (let index = 0; index < spoolIds.length; index++) {
          if (spoolIds[index])
            await createEdge({
              from_id: node.id,
              to_id: spoolIds[index],
              edge_type: 'USED_SPOOL',
              props: { sequence: index + 1 },
            })
        }
      }
      resetForm()
      if (contextualProjectId) navigate(`/projects/${contextualProjectId}`)
      else load()
    } catch {
      showToast(
        editingId
          ? 'Failed to save print — please try again'
          : 'Failed to log print — please try again',
        'error',
      )
    }
  }

  async function replaceAssociation(
    edgeId: string | null,
    targetId: string,
    edgeType: 'PART_OF' | 'SATISFIES_PLAN',
    printId: string,
  ) {
    const originalTargetId = edges.find((edge) => edge.id === edgeId)?.to_id ?? ''
    if (targetId === originalTargetId) return
    if (edgeId) await deleteEdge(edgeId)
    if (targetId)
      await createEdge({ from_id: printId, to_id: targetId, edge_type: edgeType })
  }

  async function replaceSpools(printId: string) {
    const next = spoolIds.filter(Boolean)
    const current = editingSpoolEdges.map((edge) => edge.to_id)
    if (
      current.length === next.length &&
      current.every((id, index) => id === next[index])
    )
      return
    for (const edge of editingSpoolEdges) await deleteEdge(edge.id)
    for (let index = 0; index < next.length; index++) {
      await createEdge({
        from_id: printId,
        to_id: next[index],
        edge_type: 'USED_SPOOL',
        props: { sequence: index + 1 },
      })
    }
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (
      hMToSeconds(form.actual_h, form.actual_m) === null &&
      hMToSeconds(form.planned_h, form.planned_m) === null
    ) {
      setTimeError('Print time is required')
      return
    }
    const isMetadataOnlyEdit = editingId !== null && !form.gcodeFileId
    const missing = isMetadataOnlyEdit
      ? []
      : ([
          !form.projectId && 'project',
          !form.gcodeFileId && 'GCode output',
          spoolIds.filter(Boolean).length === 0 && 'filament spool',
        ].filter(Boolean) as string[])
    if (missing.length) {
      setMissingAssociations(missing)
      return
    }
    await performSave()
  }

  const nodeById = Object.fromEntries(
    [...slicedFiles, ...gcodes, ...projects, ...plannedBoards].map((node) => [
      node.id,
      node,
    ]),
  )
  const masterForGCode = (gcodeFileId: string) =>
    edges.filter(
      (edge) => edge.edge_type === 'EXPORTED_TO' && edge.to_id === gcodeFileId,
    )
  const printDate = (print: Node) => String(print.meta.date ?? '')
  const editingPlannedBoardId =
    edges.find((edge) => edge.id === editingPlanEdgeId)?.to_id ?? null
  const plannedTargetGCodeId =
    edges.find(
      (edge) => edge.edge_type === 'TARGETS' && edge.from_id === editingPlannedBoardId,
    )?.to_id ?? null
  const isSuccessfulPlannedEdit =
    editingId !== null && editingPlannedBoardId !== null && form.result === 'success'
  const hasInvalidSuccessfulPlannedGCode =
    isSuccessfulPlannedEdit && form.gcodeFileId !== plannedTargetGCodeId
  const locksExecutionGCode = isSuccessfulPlannedEdit

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-red-700">Print Log</h1>
        <button
          onClick={() => (showForm ? resetForm() : openCreate())}
          className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700 text-sm"
        >
          + Log Print
        </button>
      </div>
      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="border rounded-lg p-4 mb-6 bg-red-50 space-y-3"
        >
          <h2 className="font-semibold text-red-700">
            {editingId ? 'Edit Print' : 'Log a Print'}
          </h2>
          {plannedBoardContext && (
            <div className="border rounded-lg bg-white p-3">
              <p className="text-xs font-medium text-gray-500">Planned board</p>
              <p className="text-sm font-medium">
                {plannedBoardContext.planned_board_label}
              </p>
              {plannedBoardContext.build_part_label && (
                <p className="text-xs text-gray-500">
                  Part: {plannedBoardContext.build_part_label}
                </p>
              )}
              {plannedBoardContext.project_label && (
                <p className="text-xs text-gray-500">
                  Project: {plannedBoardContext.project_label}
                </p>
              )}
              {!editingId && (
                <button
                  type="button"
                  onClick={() => {
                    setPlannedBoardContext(null)
                    setForm((current) => ({
                      ...current,
                      plannedBoardId: '',
                      gcodeFileId: '',
                    }))
                  }}
                  className="text-xs text-gray-500 underline"
                >
                  Clear
                </button>
              )}
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <label className="text-xs text-gray-600">
              Label
              <input
                value={form.label}
                onChange={(event) => setForm({ ...form, label: event.target.value })}
                className="w-full border rounded px-2 py-1 text-sm"
                placeholder="e.g. Lid attempt 3"
              />
            </label>
            <label className="text-xs text-gray-600">
              Date *
              <input
                type="date"
                required
                value={form.date}
                onChange={(event) => setForm({ ...form, date: event.target.value })}
                className="w-full border rounded px-2 py-1 text-sm"
              />
            </label>
            <label className="text-xs text-gray-600">
              Printer
              <input
                value={form.printer}
                onChange={(event) => setForm({ ...form, printer: event.target.value })}
                className="w-full border rounded px-2 py-1 text-sm"
              />
            </label>
            <label className="text-xs text-gray-600">
              Project
              <select
                value={form.projectId}
                onChange={(event) =>
                  setForm({ ...form, projectId: event.target.value })
                }
                className="w-full border rounded px-2 py-1 text-sm"
              >
                <option value="">— none —</option>
                {projects.map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.label}
                  </option>
                ))}
              </select>
            </label>
            <div className="col-span-2">
              <FileBrowseField
                id="gcode-file-select"
                label="GCode output"
                accept=".gcode"
                options={gcodes}
                value={form.gcodeFileId}
                onChange={(gcodeFileId) => {
                  setForm((current) => ({ ...current, gcodeFileId }))
                  resetGCodeBrowse()
                }}
                browseState={gcodeBrowseState}
                fileInputRef={gcodeFileInputRef}
                onBrowse={handleGCodeBrowse}
                onRegister={handleRegisterGCode}
                registerLabel="Register as new GCodeFile"
                disabled={
                  (Boolean(plannedBoardContext) && !editingId) || locksExecutionGCode
                }
                disabledHint={
                  locksExecutionGCode
                    ? 'Successful planned prints must use their PlannedBoard GCode target.'
                    : "Defaults to this planned board's GCode target."
                }
              />
            </div>
            <div className="col-span-2">
              <label className="text-xs text-gray-600">Filament spools</label>
              {spoolIds.map((id, index) => (
                <div className="flex gap-2 mb-1" key={index}>
                  <select
                    value={id}
                    onChange={(event) =>
                      setSpoolIds(
                        spoolIds.map((value, i) =>
                          i === index ? event.target.value : value,
                        ),
                      )
                    }
                    className="flex-1 border rounded px-2 py-1 text-sm"
                  >
                    <option value="">— select spool —</option>
                    {spools.map((spool) => (
                      <option key={spool.id} value={spool.id}>
                        {formatSpoolLabel(spool)}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => setSpoolIds(spoolIds.filter((_, i) => i !== index))}
                    aria-label="Remove spool"
                  >
                    ×
                  </button>
                </div>
              ))}
              <button
                type="button"
                onClick={() => setSpoolIds([...spoolIds, ''])}
                className="px-2 py-1 border rounded text-sm"
              >
                + Add spool
              </button>
              <button
                type="button"
                onClick={() => setShowNewSpool((open) => !open)}
                className="ml-2 px-2 py-1 border rounded text-sm"
              >
                {showNewSpool ? 'Cancel' : '+ New spool'}
              </button>
              {showNewSpool && (
                <div className="mt-2 p-3 border rounded bg-yellow-50">
                  <p className="text-xs font-medium">New filament spool</p>
                  <input
                    value={newSpool.brand}
                    onChange={(event) =>
                      setNewSpool({ ...newSpool, brand: event.target.value })
                    }
                    placeholder="e.g. Bambu"
                    className="border rounded px-2 py-1 text-sm"
                  />
                  <input
                    value={newSpool.material}
                    onChange={(event) =>
                      setNewSpool({ ...newSpool, material: event.target.value })
                    }
                    placeholder="PLA / PETG / ASA"
                    className="ml-2 border rounded px-2 py-1 text-sm"
                  />
                  <input
                    value={newSpool.color}
                    onChange={(event) =>
                      setNewSpool({ ...newSpool, color: event.target.value })
                    }
                    placeholder="e.g. White"
                    className="ml-2 border rounded px-2 py-1 text-sm"
                  />
                  <button
                    type="button"
                    onClick={handleAddSpool}
                    className="ml-2 px-3 py-1 bg-yellow-600 text-white rounded text-xs"
                  >
                    Add spool
                  </button>
                </div>
              )}
            </div>
            <label className="text-xs text-gray-600">
              Result
              <select
                value={form.result}
                onChange={(event) => setForm({ ...form, result: event.target.value })}
                className="w-full border rounded px-2 py-1 text-sm"
              >
                <option value="success">Success</option>
                <option value="fail">Fail</option>
                <option value="partial">Partial</option>
              </select>
            </label>
            <div className="text-xs text-gray-600">
              Actual time
              <div>
                <input
                  type="number"
                  min="0"
                  placeholder="0"
                  value={form.actual_h}
                  onChange={(event) =>
                    setForm({ ...form, actual_h: event.target.value })
                  }
                  className="w-16 border rounded px-2 py-1 text-sm"
                />{' '}
                h{' '}
                <input
                  type="number"
                  min="0"
                  max="59"
                  placeholder="0"
                  value={form.actual_m}
                  onChange={(event) =>
                    setForm({ ...form, actual_m: event.target.value })
                  }
                  className="w-16 border rounded px-2 py-1 text-sm"
                />{' '}
                m
              </div>
            </div>
            <div className="text-xs text-gray-600">
              Planned time
              <div>
                <input
                  type="number"
                  min="0"
                  placeholder="0"
                  value={form.planned_h}
                  onChange={(event) =>
                    setForm({ ...form, planned_h: event.target.value })
                  }
                  className="w-16 border rounded px-2 py-1 text-sm"
                />{' '}
                h{' '}
                <input
                  type="number"
                  min="0"
                  max="59"
                  placeholder="0"
                  value={form.planned_m}
                  onChange={(event) =>
                    setForm({ ...form, planned_m: event.target.value })
                  }
                  className="w-16 border rounded px-2 py-1 text-sm"
                />{' '}
                m
              </div>
            </div>
          </div>
          {timeError && <p className="text-xs text-red-600">{timeError}</p>}
          <label className="block text-xs text-gray-600">
            Notes
            <textarea
              value={form.notes}
              onChange={(event) => setForm({ ...form, notes: event.target.value })}
              className="w-full border rounded px-2 py-1 text-sm"
              rows={2}
            />
          </label>
          {missingAssociations ? (
            <div className="p-3 border rounded bg-yellow-50 space-y-2">
              <p className="text-sm">
                This print has no {missingAssociations.join(', ')} — save anyway?
              </p>
              <button
                type="button"
                onClick={() => {
                  setMissingAssociations(null)
                  performSave()
                }}
                className="px-3 py-1 bg-yellow-600 text-white rounded text-sm"
              >
                Save anyway
              </button>
              <button
                type="button"
                onClick={() => setMissingAssociations(null)}
                className="ml-2 px-3 py-1 border rounded text-sm"
              >
                Cancel
              </button>
            </div>
          ) : (
            <div className="flex gap-2">
              <button
                type="submit"
                className="px-3 py-1.5 bg-red-600 disabled:bg-gray-400 text-white rounded text-sm"
              >
                {editingId ? 'Save' : 'Log'}
              </button>
              <button
                type="button"
                onClick={resetForm}
                className="px-3 py-1.5 border rounded text-sm"
              >
                Cancel
              </button>
            </div>
          )}
        </form>
      )}
      <div className="space-y-3">
        {[...prints]
          .sort((a, b) => printDate(b).localeCompare(printDate(a)))
          .map((print) => {
            const execution = edges.find(
              (edge) => edge.edge_type === 'PRINTED_AS' && edge.to_id === print.id,
            )
            const gcode =
              execution && nodeById[execution.from_id]?.type === 'GCodeFile'
                ? nodeById[execution.from_id]
                : null
            const masters = gcode ? masterForGCode(gcode.id) : []
            const master = masters.length === 1 ? nodeById[masters[0].from_id] : null
            return (
              <div key={print.id} className="border rounded-lg p-4 bg-white">
                <div className="flex justify-between">
                  <h3 className="font-medium">{print.label}</h3>
                  <button
                    onClick={() => openEdit(print)}
                    className="text-xs text-indigo-600 underline"
                  >
                    Edit
                  </button>
                </div>
                <div className="text-xs text-gray-500 mt-1 space-y-1">
                  <div>
                    {String(print.meta.date ?? '')} · {String(print.meta.result ?? '—')}
                  </div>
                  {gcode ? (
                    <>
                      <div>GCode output: {gcode.label}</div>
                      <div>
                        {masters.length > 1
                          ? '3mf master: ambiguous provenance'
                          : master
                            ? `3mf master: ${master.label}`
                            : '3mf master: not recorded'}
                      </div>
                    </>
                  ) : (
                    <div>GCode output: unresolved legacy relationship</div>
                  )}
                  {print.meta.notes ? <div>{String(print.meta.notes)}</div> : null}
                </div>
              </div>
            )
          })}
        {!prints.length && (
          <p className="text-gray-400 text-center py-12">No prints logged yet.</p>
        )}
      </div>
    </div>
  )
}
