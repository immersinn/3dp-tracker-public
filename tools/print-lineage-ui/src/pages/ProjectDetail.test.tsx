import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ToastContainer from '../components/Toast'
import { ToastProvider } from '../context/ToastContext'
import ProjectDetail from './ProjectDetail'
import type { Node } from '../api/client'

// ---------------------------------------------------------------------------
// Mocks
// ---------------------------------------------------------------------------

const mockGetProject = vi.fn()
const mockGetEdges = vi.fn()
const mockGetNodes = vi.fn()
const mockGetProjectBuildPlan = vi.fn()
const mockCreateNode = vi.fn()
const mockCreateEdge = vi.fn()
const mockCreateBuildPart = vi.fn()
const mockCreatePlannedBoard = vi.fn()
const mockDeleteEdge = vi.fn()
const mockUpdateNode = vi.fn()
const mockDeleteNode = vi.fn()
const mockDeleteProject = vi.fn()
const mockSwapPlannedBoardOrder = vi.fn()
const mockGetLineage = vi.fn()
const mockGetProjectStatuses = vi.fn()
const mockGetTags = vi.fn()
const mockNavigate = vi.fn()

vi.mock('../api/client', () => ({
  getProject: (...args: unknown[]) => mockGetProject(...args),
  getEdges: (...args: unknown[]) => mockGetEdges(...args),
  getNodes: (...args: unknown[]) => mockGetNodes(...args),
  getProjectBuildPlan: (...args: unknown[]) => mockGetProjectBuildPlan(...args),
  createNode: (...args: unknown[]) => mockCreateNode(...args),
  createEdge: (...args: unknown[]) => mockCreateEdge(...args),
  createBuildPart: (...args: unknown[]) => mockCreateBuildPart(...args),
  createPlannedBoard: (...args: unknown[]) => mockCreatePlannedBoard(...args),
  deleteEdge: (...args: unknown[]) => mockDeleteEdge(...args),
  updateNode: (...args: unknown[]) => mockUpdateNode(...args),
  deleteNode: (...args: unknown[]) => mockDeleteNode(...args),
  deleteProject: (...args: unknown[]) => mockDeleteProject(...args),
  swapPlannedBoardOrder: (...args: unknown[]) => mockSwapPlannedBoardOrder(...args),
  getLineage: (...args: unknown[]) => mockGetLineage(...args),
  getProjectStatuses: (...args: unknown[]) => mockGetProjectStatuses(...args),
  getTags: (...args: unknown[]) => mockGetTags(...args),
}))

vi.mock('react-router-dom', async () => {
  const actual =
    await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return { ...actual, useNavigate: () => mockNavigate }
})

vi.mock('../components/LineageGraph', () => ({
  default: ({ onNodeClick }: { onNodeClick?: (n: Node) => void }) => (
    <div data-testid="lineage-graph">
      <button
        onClick={() =>
          onNodeClick?.({
            id: 'print-0001-0000-0000-000000000000',
            type: 'Print',
            label: 'print #1',
            meta: {},
            tags: [],
            path: null,
            path_hash: null,
            created_at: '2026-01-01T00:00:00',
            updated_at: '2026-01-01T00:00:00',
          })
        }
      >
        click node
      </button>
    </div>
  ),
}))

// ---------------------------------------------------------------------------
// Fixtures
// ---------------------------------------------------------------------------

const project: Node = {
  id: 'proj-0001-0000-0000-000000000000',
  type: 'Project',
  label: 'Hydroponic Tower',
  meta: { status: 'in_progress' },
  tags: [],
  path: null,
  path_hash: null,
  created_at: '2026-01-01T00:00:00',
  updated_at: '2026-01-01T00:00:00',
}

const lineageNode: Node = {
  id: 'print-0001-0000-0000-000000000000',
  type: 'Print',
  label: 'print #1',
  meta: {},
  tags: [],
  path: null,
  path_hash: null,
  created_at: '2026-01-01T00:00:00',
  updated_at: '2026-01-01T00:00:00',
}

function renderDetail(id = 'proj-0001-0000-0000-000000000000') {
  return render(
    <MemoryRouter initialEntries={[`/projects/${id}`]}>
      <ToastProvider>
        <Routes>
          <Route path="/projects/:id" element={<ProjectDetail />} />
          <Route path="/projects" element={<div>Projects list</div>} />
        </Routes>
        <ToastContainer />
      </ToastProvider>
    </MemoryRouter>,
  )
}

// Renders ProjectDetail with an in-page link to a second project id, so a
// test can trigger the `:id` param change (and the resulting reload) without
// unmounting the component — used to exercise stale-state-on-reload-failure
// paths that a plain re-render can't reach.
function renderWithNavToSecondProject() {
  return render(
    <MemoryRouter initialEntries={['/projects/proj-0001-0000-0000-000000000000']}>
      <ToastProvider>
        <Routes>
          <Route
            path="/projects/:id"
            element={
              <>
                <Link to="/projects/proj-0002-0000-0000-000000000000">
                  Go to project 2
                </Link>
                <ProjectDetail />
              </>
            }
          />
          <Route path="/projects" element={<div>Projects list</div>} />
        </Routes>
        <ToastContainer />
      </ToastProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  mockGetProject.mockResolvedValue(project)
  mockGetEdges.mockResolvedValue([])
  mockGetNodes.mockResolvedValue([])
  mockGetProjectBuildPlan.mockResolvedValue({
    project_id: project.id,
    project_label: project.label,
    total_parts: 0,
    complete_parts: 0,
    total_boards: 0,
    complete_boards: 0,
    parts: [],
  })
  mockCreateNode.mockResolvedValue({
    id: 'part-1',
    type: 'BuildPart',
    label: 'Lid',
    meta: {},
    tags: [],
    path: null,
    path_hash: null,
    created_at: '2026-01-01T00:00:00',
    updated_at: '2026-01-01T00:00:00',
  })
  mockCreateEdge.mockResolvedValue({ id: 'edge-new' })
  mockCreateBuildPart.mockResolvedValue({
    part: {
      id: 'part-1',
      type: 'BuildPart',
      label: 'Lid',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    },
    realized_by_edge: {
      id: 'edge-realized-by-1',
      from_id: 'part-1',
      to_id: 'proj-0001-0000-0000-000000000000',
      edge_type: 'REALIZED_BY',
      props: {},
    },
  })
  mockCreatePlannedBoard.mockResolvedValue({
    board: {
      id: 'board-1',
      type: 'PlannedBoard',
      label: 'lid-a_001.gcode',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    },
    requires_board_edge: {
      id: 'edge-requires-board-1',
      from_id: 'part-1',
      to_id: 'board-1',
      edge_type: 'REQUIRES_BOARD',
      props: { sequence: 1 },
    },
    targets_edge: {
      id: 'edge-targets-1',
      from_id: 'board-1',
      to_id: 'gcode-1',
      edge_type: 'TARGETS',
      props: {},
    },
  })
  mockDeleteEdge.mockResolvedValue(undefined)
  mockGetLineage.mockResolvedValue({ nodes: [], edges: [] })
  mockGetProjectStatuses.mockResolvedValue([
    { value: 'planned', label: 'Planned' },
    { value: 'in_progress', label: 'In Progress' },
  ])
  mockGetTags.mockResolvedValue([])
  mockUpdateNode.mockResolvedValue(project)
  mockDeleteNode.mockResolvedValue(undefined)
  mockDeleteProject.mockResolvedValue(undefined)
  mockSwapPlannedBoardOrder.mockResolvedValue([])
})

// ---------------------------------------------------------------------------
// Build plan
// ---------------------------------------------------------------------------

describe('ProjectDetail — build plan', () => {
  it('shows the build plan summary and planned boards', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 2,
      complete_boards: 1,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 2,
          complete_boards: 1,
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: true,
              successful_print_id: 'print-1',
              successful_print_label: 'Print #1',
            },
            {
              board_id: 'board-2',
              board_label: 'lid-b_001.gcode',
              notes: '',
              sequence: 2,
              requires_edge_id: 'req-2',
              gcode_file_id: 'g-2',
              gcode_file_label: 'lid-b_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })

    renderDetail()
    await waitFor(() => expect(screen.getByText('Build Plan')).toBeInTheDocument())
    expect(screen.getByText('Boards: 1 / 2 complete')).toBeInTheDocument()
    expect(screen.getByText('Lid')).toBeInTheDocument()
    expect(screen.getByText('lid-b_001.gcode')).toBeInTheDocument()
    expect(screen.getByText('Master: lid.3mf')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /log print/i })).toHaveAttribute(
      'href',
      '/prints?plannedBoardId=board-2',
    )
  })

  it('wraps long planned-board labels without hiding board controls', async () => {
    const longLabel =
      'PETG-CF_0.20mm_structural_profile_12h45m_0.4nozzle_plate001.gcode'
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 1,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 1,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [
            {
              board_id: 'board-1',
              board_label: longLabel,
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: longLabel,
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })

    renderDetail()
    const label = await screen.findByText(longLabel)

    expect(label).toHaveClass('min-w-0', 'break-all')
    expect(label.parentElement).toHaveClass('min-w-0')
    expect(screen.getByText(`GCode output: ${longLabel}`)).toHaveClass(
      'min-w-0',
      'break-all',
    )
    expect(screen.getByText('1.')).toBeInTheDocument()
    expect(screen.getByText('Pending')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Move board up' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Move board down' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Log print' })).toHaveAttribute(
      'href',
      '/prints?plannedBoardId=board-1',
    )
    expect(screen.getByRole('button', { name: 'Delete' })).toBeInTheDocument()
  })

  it('creates a build part linked to the project', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add build part/i }))
    expect(screen.getByRole('textbox', { name: 'Part name *' })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Description' })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Notes' })).toBeInTheDocument()
    await userEvent.type(screen.getByRole('textbox', { name: 'Part name *' }), 'Lid')
    await userEvent.click(screen.getByRole('button', { name: /save part/i }))

    await waitFor(() =>
      expect(mockCreateBuildPart).toHaveBeenCalledWith(
        'proj-0001-0000-0000-000000000000',
        {
          label: 'Lid',
          meta: { description: '', notes: '' },
        },
      ),
    )
    expect(mockCreateBuildPart).toHaveBeenCalledTimes(1)
    expect(mockCreateNode).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('adds a planned board targeting a GCodeFile to a build part', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
          boards: [],
        },
      ],
    })
    mockGetNodes.mockImplementation((type: string) => {
      if (type === 'GCodeFile') {
        return Promise.resolve([
          {
            id: 'gcode-1',
            type: 'GCodeFile',
            label: 'lid-a_001.gcode',
            meta: {},
            tags: [],
            path: null,
            path_hash: null,
            created_at: '2026-01-01T00:00:00',
            updated_at: '2026-01-01T00:00:00',
          },
        ])
      }
      return Promise.resolve([])
    })
    mockCreatePlannedBoard.mockResolvedValueOnce({
      board: {
        id: 'board-1',
        type: 'PlannedBoard',
        label: 'lid-a_001.gcode',
        meta: { notes: 'First board' },
        tags: [],
        path: null,
        path_hash: null,
        created_at: '2026-01-01T00:00:00',
        updated_at: '2026-01-01T00:00:00',
      },
      requires_board_edge: {
        id: 'edge-requires-board-1',
        from_id: 'part-1',
        to_id: 'board-1',
        edge_type: 'REQUIRES_BOARD',
        props: { sequence: 1 },
      },
      targets_edge: {
        id: 'edge-targets-1',
        from_id: 'board-1',
        to_id: 'gcode-1',
        edge_type: 'TARGETS',
        props: {},
      },
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add board/i }))
    expect(screen.getByRole('combobox', { name: 'GCode output *' })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Notes' })).toBeInTheDocument()
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output *' }),
      'gcode-1',
    )
    await userEvent.type(screen.getByRole('textbox'), 'First board')
    await userEvent.click(screen.getByRole('button', { name: /^add board$/i }))

    await waitFor(() =>
      expect(mockCreatePlannedBoard).toHaveBeenCalledWith('part-1', {
        target_gcode_file_id: 'gcode-1',
        sequence: 1,
        label: 'lid-a_001.gcode',
        meta: { notes: 'First board' },
      }),
    )
    expect(mockCreatePlannedBoard).toHaveBeenCalledTimes(1)
    expect(mockCreateNode).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('computes the next board sequence from the max existing sequence, not the board count (handles gaps)', async () => {
    // Simulate a part where the middle board (sequence 2) was deleted,
    // leaving boards at sequence 1 and 3 — only 2 boards remain, but the
    // next sequence must be 4, not boards.length + 1 (== 3).
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 2,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 2,
          complete_boards: 0,
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'gcode-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
            {
              board_id: 'board-3',
              board_label: 'lid-a_003.gcode',
              notes: '',
              sequence: 3,
              requires_edge_id: 'req-3',
              gcode_file_id: 'gcode-3',
              gcode_file_label: 'lid-a_003.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })
    mockGetNodes.mockImplementation((type: string) => {
      if (type === 'GCodeFile') {
        return Promise.resolve([
          {
            id: 'gcode-4',
            type: 'GCodeFile',
            label: 'lid-a_004.gcode',
            meta: {},
            tags: [],
            path: null,
            path_hash: null,
            created_at: '2026-01-01T00:00:00',
            updated_at: '2026-01-01T00:00:00',
          },
        ])
      }
      return Promise.resolve([])
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add board/i }))

    expect(screen.getByText('Sequence will be set to 4.')).toBeInTheDocument()

    mockCreatePlannedBoard.mockResolvedValueOnce({
      board: {
        id: 'board-4',
        type: 'PlannedBoard',
        label: 'lid-a_004.gcode',
        meta: { notes: '' },
        tags: [],
        path: null,
        path_hash: null,
        created_at: '2026-01-01T00:00:00',
        updated_at: '2026-01-01T00:00:00',
      },
      requires_board_edge: {
        id: 'edge-requires-board-4',
        from_id: 'part-1',
        to_id: 'board-4',
        edge_type: 'REQUIRES_BOARD',
        props: { sequence: 4 },
      },
      targets_edge: {
        id: 'edge-targets-4',
        from_id: 'board-4',
        to_id: 'gcode-4',
        edge_type: 'TARGETS',
        props: {},
      },
    })
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output *' }),
      'gcode-4',
    )
    await userEvent.click(screen.getByRole('button', { name: /^add board$/i }))

    await waitFor(() =>
      expect(mockCreatePlannedBoard).toHaveBeenCalledWith('part-1', {
        target_gcode_file_id: 'gcode-4',
        sequence: 4,
        label: 'lid-a_004.gcode',
        meta: { notes: '' },
      }),
    )
  })

  it('browses a GCode filename that matches an existing GCodeFile and pre-selects it', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
          boards: [],
        },
      ],
    })
    mockGetNodes.mockImplementation((type: string) => {
      if (type === 'GCodeFile') {
        return Promise.resolve([
          {
            id: 'gcode-1',
            type: 'GCodeFile',
            label: 'lid-a_001.gcode',
            meta: {},
            tags: [],
            path: null,
            path_hash: null,
            created_at: '2026-01-01T00:00:00',
            updated_at: '2026-01-01T00:00:00',
          },
        ])
      }
      return Promise.resolve([])
    })

    const { container } = renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add board/i }))

    const fileInput = container.querySelector(
      'input[type="file"][accept=".gcode"]',
    ) as HTMLInputElement
    await userEvent.upload(fileInput, new File(['gcode'], 'lid-a_001.gcode'))

    expect(await screen.findByText(/lid-a_001\.gcode matched/i)).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'GCode output *' })).toHaveValue(
      'gcode-1',
    )
  })

  it('registers a new SlicedFile master via browse and links it to the part', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })
    const newSlicedFile = {
      id: 'slice-new',
      type: 'SlicedFile' as const,
      label: 'lid.3mf',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    }
    let slicedListLoaded = false
    mockGetNodes.mockImplementation((type: string) => {
      if (type === 'SlicedFile')
        return Promise.resolve(slicedListLoaded ? [newSlicedFile] : [])
      return Promise.resolve([])
    })
    mockCreateNode.mockResolvedValueOnce(newSlicedFile)

    const { container } = renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add master/i }))

    const fileInput = container.querySelector(
      'input[type="file"][accept=".3mf,.chitubox,.lys"]',
    ) as HTMLInputElement
    await userEvent.upload(fileInput, new File(['3mf'], 'lid.3mf'))
    slicedListLoaded = true
    await userEvent.click(
      await screen.findByRole('button', { name: 'Register as new SlicedFile' }),
    )

    await waitFor(() =>
      expect(mockCreateNode).toHaveBeenCalledWith({
        type: 'SlicedFile',
        label: 'lid.3mf',
        meta: {},
      }),
    )
    await userEvent.click(screen.getByRole('button', { name: 'Add master' }))

    await waitFor(() =>
      expect(mockCreateEdge).toHaveBeenCalledWith({
        from_id: 'part-1',
        to_id: 'slice-new',
        edge_type: 'REFERENCES',
      }),
    )
  })

  it('removes a 3mf master reference from a part', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
          boards: [],
        },
      ],
    })
    mockGetEdges.mockImplementation((fromId?: string) => {
      if (fromId === undefined || fromId === 'part-1') {
        return Promise.resolve([
          {
            id: 'ref-edge-1',
            from_id: 'part-1',
            to_id: 'slice-1',
            edge_type: 'REFERENCES',
            props: {},
          },
        ])
      }
      return Promise.resolve([])
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(
      screen.getByRole('button', { name: 'Remove master reference lid.3mf' }),
    )

    await waitFor(() => expect(mockDeleteEdge).toHaveBeenCalledWith('ref-edge-1'))
  })

  it('clears the board-add form fields when switching from one part to another', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 2,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
        {
          part_id: 'part-2',
          part_label: 'Base',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))

    // Open Part 1's "Add board" form and type some notes into it
    const addBoardButtons = screen.getAllByRole('button', { name: /\+ add board/i })
    await userEvent.click(addBoardButtons[0])
    await userEvent.type(screen.getByRole('textbox'), 'Notes for Lid')
    expect(screen.getByRole('textbox')).toHaveValue('Notes for Lid')

    // Switch directly to Part 2's "Add board" form without cancelling first.
    // Part 1's button now reads "Cancel", so the only remaining "+ Add board"
    // match is Part 2's.
    const addBoardButtonsAfter = screen.getAllByRole('button', {
      name: /\+ add board/i,
    })
    expect(addBoardButtonsAfter).toHaveLength(1)
    await userEvent.click(addBoardButtonsAfter[0])

    // Only one form should be open, and it should be reset (not carrying Part 1's notes)
    expect(screen.getByRole('textbox')).toHaveValue('')
  })

  it('reorders planned boards with the atomic API operation', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 2,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 2,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
            {
              board_id: 'board-2',
              board_label: 'lid-b_001.gcode',
              notes: '',
              sequence: 2,
              requires_edge_id: 'req-2',
              gcode_file_id: 'g-2',
              gcode_file_label: 'lid-b_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    const moveUpButtons = screen.getAllByRole('button', { name: 'Move board up' })
    const moveDownButtons = screen.getAllByRole('button', { name: 'Move board down' })
    expect(moveUpButtons).toHaveLength(2)
    expect(moveDownButtons).toHaveLength(2)
    for (const button of [...moveUpButtons, ...moveDownButtons]) {
      expect(button).toHaveAttribute('type', 'button')
    }
    await userEvent.click(moveDownButtons[0])

    await waitFor(() =>
      expect(mockSwapPlannedBoardOrder).toHaveBeenCalledWith(
        'part-1',
        'board-1',
        'board-2',
      ),
    )
    expect(mockDeleteEdge).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('does not compose reorder from individual edge writes', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 2,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 2,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
            {
              board_id: 'board-2',
              board_label: 'lid-b_001.gcode',
              notes: '',
              sequence: 2,
              requires_edge_id: 'req-2',
              gcode_file_id: 'g-2',
              gcode_file_label: 'lid-b_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getAllByRole('button', { name: 'Move board down' })[0])

    await waitFor(() => expect(mockSwapPlannedBoardOrder).toHaveBeenCalledTimes(1))
    expect(mockDeleteEdge).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('deletes a planned board', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 1,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 1,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: 'Delete' }))

    await waitFor(() => expect(mockDeleteNode).toHaveBeenCalledWith('board-1'))
  })
})

// ---------------------------------------------------------------------------
// Name edit
// ---------------------------------------------------------------------------

describe('ProjectDetail — name edit', () => {
  it('shows the project label in the heading', async () => {
    renderDetail()
    await waitFor(() =>
      expect(screen.getByText('Hydroponic Tower')).toBeInTheDocument(),
    )
  })

  it('pre-fills the name input with the current label when Edit is clicked', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /^edit$/i }))
    const input = screen.getByRole('textbox', { name: /name/i })
    expect((input as HTMLInputElement).value).toBe('Hydroponic Tower')
  })

  it('calls updateNode with new label on Save', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /^edit$/i }))
    const input = screen.getByRole('textbox', { name: /name/i })
    await userEvent.clear(input)
    await userEvent.type(input, 'Tower v2')
    await userEvent.click(screen.getByRole('button', { name: /^save$/i }))
    expect(mockUpdateNode).toHaveBeenCalledWith(
      'proj-0001-0000-0000-000000000000',
      expect.objectContaining({ label: 'Tower v2' }),
    )
  })

  it('cancels edit without calling updateNode', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /^edit$/i }))
    await userEvent.click(screen.getByRole('button', { name: /^cancel$/i }))
    expect(mockUpdateNode).not.toHaveBeenCalled()
    expect(screen.queryByRole('textbox', { name: /name/i })).not.toBeInTheDocument()
  })
})

// ---------------------------------------------------------------------------
// Tag edit
// ---------------------------------------------------------------------------

describe('ProjectDetail — tag edit', () => {
  it('initializes tag pills and saves add/remove changes that appear after reload', async () => {
    const taggedProject = { ...project, tags: ['fdm', 'obsolete'] }
    const updatedProject = { ...project, tags: ['fdm', 'Flexible'] }
    mockGetProject
      .mockResolvedValueOnce(taggedProject)
      .mockResolvedValueOnce(updatedProject)
    mockGetTags.mockResolvedValue(['fdm', 'petg'])
    mockUpdateNode.mockResolvedValue(updatedProject)

    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /^edit$/i }))

    expect(screen.getByText('fdm')).toBeInTheDocument()
    expect(screen.getByText('obsolete')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /remove tag obsolete/i }))
    await userEvent.type(
      screen.getByRole('combobox', { name: /tags/i }),
      'Flexible{Enter}',
    )
    await userEvent.click(screen.getByRole('button', { name: /^save$/i }))

    await waitFor(() =>
      expect(mockUpdateNode).toHaveBeenCalledWith(
        project.id,
        expect.objectContaining({ tags: ['fdm', 'Flexible'] }),
      ),
    )
    await waitFor(() => expect(mockGetProject).toHaveBeenCalledTimes(2))
    expect(screen.queryByRole('combobox', { name: /tags/i })).not.toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('Flexible')).toBeInTheDocument())
    expect(screen.queryByText('obsolete')).not.toBeInTheDocument()
  })
})

// ---------------------------------------------------------------------------
// Delete
// ---------------------------------------------------------------------------

describe('ProjectDetail — delete', () => {
  it('shows inline confirm prompt when Delete project is clicked', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /delete project/i }))
    expect(screen.getByText(/this cannot be undone/i)).toBeInTheDocument()
  })

  it('calls deleteProject and navigates to /projects on confirm', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /delete project/i }))
    await userEvent.click(screen.getByRole('button', { name: /confirm/i }))
    await waitFor(() =>
      expect(mockDeleteProject).toHaveBeenCalledWith(
        'proj-0001-0000-0000-000000000000',
      ),
    )
    expect(mockNavigate).toHaveBeenCalledWith('/projects')
  })

  it('cancels delete without calling deleteProject', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /delete project/i }))
    await userEvent.click(screen.getByRole('button', { name: /^cancel$/i }))
    expect(mockDeleteProject).not.toHaveBeenCalled()
    expect(screen.queryByText(/this cannot be undone/i)).not.toBeInTheDocument()
  })

  it('requires an explicit override before cascading a project build plan', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /delete project/i }))
    await userEvent.click(screen.getByRole('button', { name: /^confirm$/i }))

    expect(mockDeleteProject).not.toHaveBeenCalled()
    expect(screen.getByText(/permanently remove all build parts/i)).toBeInTheDocument()

    await userEvent.click(
      screen.getByRole('button', { name: /delete project and build plan/i }),
    )
    await waitFor(() =>
      expect(mockDeleteProject).toHaveBeenCalledWith(
        'proj-0001-0000-0000-000000000000',
        true,
      ),
    )
  })
})

// ---------------------------------------------------------------------------
// Name edit — heading updates after save
// ---------------------------------------------------------------------------

describe('ProjectDetail — heading update after save', () => {
  it('heading updates to the new label after a successful save', async () => {
    const updated = { ...project, label: 'Tower v2' }
    mockGetProject.mockResolvedValueOnce(project).mockResolvedValueOnce(updated)
    mockUpdateNode.mockResolvedValue(updated)

    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /^edit$/i }))
    const input = screen.getByRole('textbox', { name: /name/i })
    await userEvent.clear(input)
    await userEvent.type(input, 'Tower v2')
    await userEvent.click(screen.getByRole('button', { name: /^save$/i }))
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Tower v2' })).toBeInTheDocument(),
    )
  })
})

// ---------------------------------------------------------------------------
// Lineage section
// ---------------------------------------------------------------------------

describe('ProjectDetail — lineage section', () => {
  it('shows the Lineage section when lineage has more than one node', async () => {
    mockGetLineage.mockResolvedValue({ nodes: [project, lineageNode], edges: [] })
    renderDetail()
    await waitFor(() => expect(screen.getByText('Lineage')).toBeInTheDocument())
    expect(screen.getByTestId('lineage-graph')).toBeInTheDocument()
  })

  it('hides the Lineage section when lineage has only the root node', async () => {
    mockGetLineage.mockResolvedValue({ nodes: [project], edges: [] })
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    expect(screen.queryByText('Lineage')).not.toBeInTheDocument()
  })

  it('shows a NodeCard for the clicked lineage node', async () => {
    mockGetLineage.mockResolvedValue({ nodes: [project, lineageNode], edges: [] })
    renderDetail()
    await waitFor(() => screen.getByTestId('lineage-graph'))
    await userEvent.click(screen.getByRole('button', { name: /click node/i }))
    await waitFor(() => expect(screen.getByText('print #1')).toBeInTheDocument())
  })
})

// ---------------------------------------------------------------------------
// Project field rendering
// ---------------------------------------------------------------------------

describe('ProjectDetail — project field rendering', () => {
  it('renders project description, notes, and tags when present', async () => {
    mockGetProject.mockResolvedValue({
      ...project,
      meta: {
        ...project.meta,
        description: 'A tower for hydroponics.',
        notes: 'Water weekly.',
      },
      tags: ['garden', 'diy'],
    })
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    expect(screen.getByText('A tower for hydroponics.')).toBeInTheDocument()
    expect(screen.getByText('Water weekly.')).toBeInTheDocument()
    expect(screen.getByText('garden')).toBeInTheDocument()
    expect(screen.getByText('diy')).toBeInTheDocument()
  })

  it('falls back to the raw status value when it has no matching status option', async () => {
    mockGetProject.mockResolvedValue({
      ...project,
      meta: { ...project.meta, status: 'archived' },
    })
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    expect(screen.getByText('archived')).toBeInTheDocument()
  })

  it('renders linked PrinterProject, SourceLink, and DocFile sections', async () => {
    mockGetEdges.mockImplementation((fromId?: string) => {
      if (fromId === project.id) {
        return Promise.resolve([
          {
            id: 'e-pp',
            from_id: project.id,
            to_id: 'pp-1',
            edge_type: 'INCLUDES',
            props: {},
          },
          {
            id: 'e-sl',
            from_id: project.id,
            to_id: 'sl-1',
            edge_type: 'INCLUDES',
            props: {},
          },
          {
            id: 'e-doc',
            from_id: project.id,
            to_id: 'doc-1',
            edge_type: 'INCLUDES',
            props: {},
          },
        ])
      }
      return Promise.resolve([])
    })
    const nodeById: Record<string, Node> = {
      'pp-1': {
        id: 'pp-1',
        type: 'PrinterProject',
        label: 'Printer Slot A',
        meta: {},
        tags: [],
        path: null,
        path_hash: null,
        created_at: '2026-01-01T00:00:00',
        updated_at: '2026-01-01T00:00:00',
      },
      'sl-1': {
        id: 'sl-1',
        type: 'SourceLink',
        label: 'Thingiverse listing',
        meta: {},
        tags: [],
        path: null,
        path_hash: null,
        created_at: '2026-01-01T00:00:00',
        updated_at: '2026-01-01T00:00:00',
      },
      'doc-1': {
        id: 'doc-1',
        type: 'DocFile',
        label: 'assembly-notes.pdf',
        meta: {},
        tags: [],
        path: null,
        path_hash: null,
        created_at: '2026-01-01T00:00:00',
        updated_at: '2026-01-01T00:00:00',
      },
    }
    mockGetNodes.mockImplementation((type?: string) =>
      Promise.resolve(type === undefined ? Object.values(nodeById) : []),
    )

    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await waitFor(() =>
      expect(screen.getByText('Printer Projects')).toBeInTheDocument(),
    )
    expect(screen.getByText('Printer Slot A')).toBeInTheDocument()
    expect(screen.getByText('Source Links')).toBeInTheDocument()
    expect(screen.getByText('Thingiverse listing')).toBeInTheDocument()
    expect(screen.getByText('Documents')).toBeInTheDocument()
    expect(screen.getByText('assembly-notes.pdf')).toBeInTheDocument()
  })

  it('loads linked nodes and file selectors beyond the first node page', async () => {
    const fullPage = (type: Node['type'], prefix: string): Node[] =>
      Array.from({ length: 1000 }, (_, index) => ({
        id: `${prefix}-${index}`,
        type,
        label: `${prefix}-${index}`,
        meta: {},
        tags: [],
        path: null,
        path_hash: null,
        created_at: '2026-01-01T00:00:00',
        updated_at: '2026-01-01T00:00:00',
      }))
    const pageTwoMaster: Node = {
      id: 'master-page-two',
      type: 'SlicedFile',
      label: 'page-two-master.3mf',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    }
    const pageTwoGCode: Node = {
      id: 'gcode-page-two',
      type: 'GCodeFile',
      label: 'page-two-output.gcode',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    }
    const pageTwoLinkedNode: Node = {
      id: 'linked-page-two',
      type: 'SourceLink',
      label: 'Page two source link',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    }

    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [
            { id: 'existing-master', label: 'lid.3mf', path: null },
          ],
          boards: [],
        },
      ],
    })
    mockGetEdges.mockImplementation((fromId?: string) =>
      Promise.resolve(
        fromId === project.id
          ? [
              {
                id: 'linked-edge',
                from_id: project.id,
                to_id: pageTwoLinkedNode.id,
                edge_type: 'INCLUDES',
                props: {},
              },
            ]
          : [],
      ),
    )
    mockGetNodes.mockImplementation(
      (type?: Node['type'], _limit?: number, offset = 0) => {
        if (offset === 0) {
          if (type === 'SlicedFile')
            return Promise.resolve(fullPage('SlicedFile', 'master'))
          if (type === 'GCodeFile')
            return Promise.resolve(fullPage('GCodeFile', 'gcode'))
          return Promise.resolve(fullPage('CADFile', 'node'))
        }
        if (offset === 1000) {
          if (type === 'SlicedFile') return Promise.resolve([pageTwoMaster])
          if (type === 'GCodeFile') return Promise.resolve([pageTwoGCode])
          return Promise.resolve([pageTwoLinkedNode])
        }
        return Promise.resolve([])
      },
    )

    renderDetail()

    await waitFor(() => {
      expect(mockGetNodes).toHaveBeenCalledWith('SlicedFile', 1000, 1000)
      expect(mockGetNodes).toHaveBeenCalledWith('GCodeFile', 1000, 1000)
      expect(mockGetNodes).toHaveBeenCalledWith(undefined, 1000, 1000)
    })
    expect(mockGetNodes).not.toHaveBeenCalledWith('SlicedFile', 1000, 2000)
    expect(mockGetNodes).not.toHaveBeenCalledWith('GCodeFile', 1000, 2000)
    expect(mockGetNodes).not.toHaveBeenCalledWith(undefined, 1000, 2000)
    expect(await screen.findByText('Page two source link')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /\+ add master/i }))
    expect(
      screen.getByRole('option', { name: pageTwoMaster.label }),
    ).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /\+ add board/i }))
    expect(screen.getByRole('option', { name: pageTwoGCode.label })).toBeInTheDocument()
  })

  it('preserves paged file inventories after registering GCode and Sliced files', async () => {
    const page = (type: Node['type'], prefix: string): Node[] =>
      Array.from({ length: 1000 }, (_, index) => ({
        id: `${prefix}-${index}`,
        type,
        label: `${prefix}-${index}`,
        meta: {},
        tags: [],
        path: null,
        path_hash: null,
        created_at: '2026-01-01T00:00:00',
        updated_at: '2026-01-01T00:00:00',
      }))
    const beyondFirstSlicedPage: Node = {
      id: 'slice-page-two',
      type: 'SlicedFile',
      label: 'retained-master.3mf',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    }
    const beyondFirstGCodePage: Node = {
      id: 'gcode-page-two',
      type: 'GCodeFile',
      label: 'retained-output.gcode',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    }
    const registeredSliced: Node = {
      ...beyondFirstSlicedPage,
      id: 'slice-new',
      label: 'new-master.3mf',
    }
    const registeredGCode: Node = {
      ...beyondFirstGCodePage,
      id: 'gcode-new',
      label: 'new-output.gcode',
    }
    let slicedRegistered = false
    let gcodeRegistered = false

    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [
            { id: 'slice-existing', label: 'lid.3mf', path: null },
          ],
          boards: [],
        },
      ],
    })
    mockGetNodes.mockImplementation(
      (type?: Node['type'], _limit?: number, offset = 0) => {
        if (type === 'SlicedFile') {
          if (offset === 0) return Promise.resolve(page('SlicedFile', 'slice'))
          if (offset === 1000)
            return Promise.resolve(
              slicedRegistered
                ? [beyondFirstSlicedPage, registeredSliced]
                : [beyondFirstSlicedPage],
            )
        }
        if (type === 'GCodeFile') {
          if (offset === 0) return Promise.resolve(page('GCodeFile', 'gcode'))
          if (offset === 1000)
            return Promise.resolve(
              gcodeRegistered
                ? [beyondFirstGCodePage, registeredGCode]
                : [beyondFirstGCodePage],
            )
        }
        return Promise.resolve([])
      },
    )
    mockCreateNode.mockImplementation(({ type }: { type: Node['type'] }) =>
      Promise.resolve(type === 'SlicedFile' ? registeredSliced : registeredGCode),
    )

    const { container } = renderDetail()
    await waitFor(() => {
      expect(mockGetNodes).toHaveBeenCalledWith('SlicedFile', 1000, 1000)
      expect(mockGetNodes).toHaveBeenCalledWith('GCodeFile', 1000, 1000)
    })

    await userEvent.click(screen.getByRole('button', { name: /\+ add master/i }))
    const slicedInput = container.querySelector(
      'input[type="file"][accept=".3mf,.chitubox,.lys"]',
    ) as HTMLInputElement
    await userEvent.upload(slicedInput, new File(['3mf'], registeredSliced.label))
    slicedRegistered = true
    await userEvent.click(
      await screen.findByRole('button', { name: 'Register as new SlicedFile' }),
    )

    const slicedSelector = screen.getByRole('combobox', { name: '3mf master' })
    await waitFor(() => expect(slicedSelector).toHaveValue(registeredSliced.id))
    expect(
      screen.getByRole('option', { name: beyondFirstSlicedPage.label }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('option', { name: registeredSliced.label }),
    ).toBeInTheDocument()
    await userEvent.selectOptions(slicedSelector, beyondFirstSlicedPage.id)
    expect(slicedSelector).toHaveValue(beyondFirstSlicedPage.id)

    await userEvent.click(
      screen.getByRole('button', { name: 'Cancel adding master' }),
    )
    await userEvent.click(screen.getByRole('button', { name: /\+ add board/i }))
    const gcodeInput = container.querySelector(
      'input[type="file"][accept=".gcode"]',
    ) as HTMLInputElement
    await userEvent.upload(gcodeInput, new File(['gcode'], registeredGCode.label))
    gcodeRegistered = true
    await userEvent.click(
      await screen.findByRole('button', { name: 'Register as new GCodeFile' }),
    )

    const gcodeSelector = screen.getByRole('combobox', { name: 'GCode output *' })
    await waitFor(() => expect(gcodeSelector).toHaveValue(registeredGCode.id))
    expect(
      screen.getByRole('option', { name: beyondFirstGCodePage.label }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('option', { name: registeredGCode.label }),
    ).toBeInTheDocument()
    await userEvent.selectOptions(gcodeSelector, beyondFirstGCodePage.id)
    expect(gcodeSelector).toHaveValue(beyondFirstGCodePage.id)

    const callsFor = (type: Node['type']) =>
      mockGetNodes.mock.calls.filter(([calledType]) => calledType === type)
    expect(callsFor('SlicedFile')).toHaveLength(4)
    expect(callsFor('GCodeFile')).toHaveLength(4)
  }, 10_000)

  it('renders a part description and board notes when present', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 1,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: 'Top cover of the tower.',
          notes: '',
          total_boards: 1,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: 'Print in PETG.',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    expect(screen.getByText('Top cover of the tower.')).toBeInTheDocument()
    expect(screen.getByText('Print in PETG.')).toBeInTheDocument()
  })
})

// ---------------------------------------------------------------------------
// Load / save / lineage failures
// ---------------------------------------------------------------------------

describe('ProjectDetail — load, save, and lineage failures', () => {
  it('shows a toast when the project fails to load', async () => {
    mockGetProject.mockRejectedValue(new Error('network error'))
    renderDetail()
    await waitFor(() =>
      expect(screen.getByText('Failed to load project')).toBeInTheDocument(),
    )
  })

  it('drops a linked node absent from the node listing without failing the page', async () => {
    mockGetEdges.mockImplementation((fromId?: string) => {
      if (fromId === project.id) {
        return Promise.resolve([
          {
            id: 'e-bad',
            from_id: project.id,
            to_id: 'missing-1',
            edge_type: 'INCLUDES',
            props: {},
          },
        ])
      }
      return Promise.resolve([])
    })
    mockGetNodes.mockResolvedValue([])

    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    expect(screen.queryByText('Failed to load project')).not.toBeInTheDocument()
    expect(screen.queryByText('Printer Projects')).not.toBeInTheDocument()
  })

  it('shows a toast when the project name is empty on save', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /^edit$/i }))
    const input = screen.getByRole('textbox', { name: /name/i })
    await userEvent.clear(input)
    await userEvent.click(screen.getByRole('button', { name: /^save$/i }))
    expect(screen.getByText('Project name cannot be empty')).toBeInTheDocument()
    expect(mockUpdateNode).not.toHaveBeenCalled()
  })

  it('shows a toast when saving the project fails', async () => {
    mockUpdateNode.mockRejectedValue(new Error('server error'))
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /^edit$/i }))
    const input = screen.getByRole('textbox', { name: /name/i })
    await userEvent.clear(input)
    await userEvent.type(input, 'Tower v2')
    await userEvent.click(screen.getByRole('button', { name: /^save$/i }))
    await waitFor(() =>
      expect(screen.getByText('Failed to save project')).toBeInTheDocument(),
    )
  })

  it('shows a toast when lineage fails to load', async () => {
    mockGetLineage.mockRejectedValue(new Error('lineage error'))
    renderDetail()
    await waitFor(() =>
      expect(screen.getByText('Failed to load lineage')).toBeInTheDocument(),
    )
  })

  it('shows a toast when deleting the project fails', async () => {
    mockDeleteProject.mockRejectedValue(new Error('server error'))
    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /delete project/i }))
    await userEvent.click(screen.getByRole('button', { name: /^confirm$/i }))
    await waitFor(() =>
      expect(screen.getByText('Failed to delete project')).toBeInTheDocument(),
    )
    expect(mockNavigate).not.toHaveBeenCalled()
  })
})

// ---------------------------------------------------------------------------
// Build part creation and deletion
// ---------------------------------------------------------------------------

describe('ProjectDetail — build part creation and deletion', () => {
  it('shows a toast when the part name is empty', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add build part/i }))
    await userEvent.click(screen.getByRole('button', { name: /save part/i }))
    expect(screen.getByText('Part name is required')).toBeInTheDocument()
    expect(mockCreateBuildPart).not.toHaveBeenCalled()
  })

  it('creates a build part with a description and notes', async () => {
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add build part/i }))
    await userEvent.type(screen.getByPlaceholderText('e.g. Lid'), 'Lid')
    const [, descriptionInput, notesInput] = screen.getAllByRole('textbox')
    await userEvent.type(descriptionInput, 'Top cover')
    await userEvent.type(notesInput, 'Print slow')
    await userEvent.click(screen.getByRole('button', { name: /save part/i }))

    await waitFor(() =>
      expect(mockCreateBuildPart).toHaveBeenCalledWith(
        'proj-0001-0000-0000-000000000000',
        {
          label: 'Lid',
          meta: { description: 'Top cover', notes: 'Print slow' },
        },
      ),
    )
  })

  it('shows a toast when creating a build part fails', async () => {
    mockCreateBuildPart.mockRejectedValue(new Error('server error'))
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add build part/i }))
    await userEvent.type(screen.getByPlaceholderText('e.g. Lid'), 'Lid')
    await userEvent.click(screen.getByRole('button', { name: /save part/i }))
    await waitFor(() =>
      expect(screen.getByText('Failed to create build part')).toBeInTheDocument(),
    )
  })

  it('deletes a build part and reloads the build plan', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: 'Delete part' }))

    await waitFor(() => expect(mockDeleteNode).toHaveBeenCalledWith('part-1'))
    expect(mockGetProjectBuildPlan).toHaveBeenCalledTimes(2)
  })

  it('shows a toast when deleting a build part fails', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })
    mockDeleteNode.mockRejectedValue(new Error('server error'))

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: 'Delete part' }))

    await waitFor(() =>
      expect(screen.getByText('Failed to delete build part')).toBeInTheDocument(),
    )
  })
})

// ---------------------------------------------------------------------------
// Planned board guards and errors
// ---------------------------------------------------------------------------

describe('ProjectDetail — planned board guards and errors', () => {
  function onePartBuildPlan() {
    return {
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    }
  }

  function slicedFileFixture() {
    return {
      id: 'slice-1',
      type: 'SlicedFile' as const,
      label: 'lid-a_001.3mf',
      meta: {},
      tags: [],
      path: null,
      path_hash: null,
      created_at: '2026-01-01T00:00:00',
      updated_at: '2026-01-01T00:00:00',
    }
  }

  it('shows a toast when no GCode output is selected', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      ...onePartBuildPlan(),
      parts: [
        {
          ...onePartBuildPlan().parts[0],
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
        },
      ],
    })
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add board/i }))
    await userEvent.click(screen.getByRole('button', { name: /^add board$/i }))
    expect(screen.getByText('Select a GCode output first')).toBeInTheDocument()
    expect(mockCreatePlannedBoard).not.toHaveBeenCalled()
  })

  it('shows a toast when adding a planned board fails', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      ...onePartBuildPlan(),
      parts: [
        {
          ...onePartBuildPlan().parts[0],
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
        },
      ],
    })
    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(
        type === 'GCodeFile'
          ? [
              {
                ...slicedFileFixture(),
                id: 'gcode-1',
                type: 'GCodeFile',
                label: 'lid.gcode',
              },
            ]
          : [],
      ),
    )
    mockCreatePlannedBoard.mockRejectedValue(new Error('server error'))

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add board/i }))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output *' }),
      'gcode-1',
    )
    await userEvent.click(screen.getByRole('button', { name: /^add board$/i }))

    await waitFor(() =>
      expect(screen.getByText('Failed to add planned board')).toBeInTheDocument(),
    )
  })

  it('shows a toast when registering a browsed GCodeFile fails', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      ...onePartBuildPlan(),
      parts: [
        {
          ...onePartBuildPlan().parts[0],
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
        },
      ],
    })
    mockGetNodes.mockResolvedValue([])
    mockCreateNode.mockRejectedValue(new Error('server error'))

    const { container } = renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add board/i }))

    const fileInput = container.querySelector(
      'input[type="file"][accept=".gcode"]',
    ) as HTMLInputElement
    await userEvent.upload(fileInput, new File(['gcode'], 'unmatched.gcode'))
    await userEvent.click(
      await screen.findByRole('button', { name: 'Register as new GCodeFile' }),
    )

    await waitFor(() =>
      expect(screen.getByText('Failed to register GCodeFile')).toBeInTheDocument(),
    )
  })

  it('moves a board up in sequence', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 2,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 2,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
            {
              board_id: 'board-2',
              board_label: 'lid-b_001.gcode',
              notes: '',
              sequence: 2,
              requires_edge_id: 'req-2',
              gcode_file_id: 'g-2',
              gcode_file_label: 'lid-b_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    const upButtons = screen.getAllByRole('button', { name: 'Move board up' })
    await userEvent.click(upButtons[1])

    await waitFor(() =>
      expect(mockSwapPlannedBoardOrder).toHaveBeenCalledWith(
        'part-1',
        'board-2',
        'board-1',
      ),
    )
  })

  it('shows a toast and reloads when reordering boards fails', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 2,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 2,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
            {
              board_id: 'board-2',
              board_label: 'lid-b_001.gcode',
              notes: '',
              sequence: 2,
              requires_edge_id: 'req-2',
              gcode_file_id: 'g-2',
              gcode_file_label: 'lid-b_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })
    mockSwapPlannedBoardOrder.mockRejectedValue(new Error('server error'))

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getAllByRole('button', { name: 'Move board down' })[0])

    await waitFor(() =>
      expect(screen.getByText('Failed to reorder boards')).toBeInTheDocument(),
    )
    expect(mockGetProjectBuildPlan).toHaveBeenCalledTimes(2)
  })

  it('shows a toast when deleting a planned board fails', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 1,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 1,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [
            {
              board_id: 'board-1',
              board_label: 'lid-a_001.gcode',
              notes: '',
              sequence: 1,
              requires_edge_id: 'req-1',
              gcode_file_id: 'g-1',
              gcode_file_label: 'lid-a_001.gcode',
              gcode_file_path: null,
              completed: false,
              successful_print_id: null,
              successful_print_label: null,
            },
          ],
        },
      ],
    })
    mockDeleteNode.mockRejectedValue(new Error('server error'))

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: 'Delete' }))

    await waitFor(() =>
      expect(screen.getByText('Failed to delete planned board')).toBeInTheDocument(),
    )
  })
})

// ---------------------------------------------------------------------------
// 3mf master reference guards and errors
// ---------------------------------------------------------------------------

describe('ProjectDetail — 3mf master reference guards and errors', () => {
  function partWithReference() {
    return {
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [{ id: 'slice-1', label: 'lid.3mf', path: null }],
          boards: [],
        },
      ],
    }
  }

  const slicedFileFixture = {
    id: 'slice-1',
    type: 'SlicedFile' as const,
    label: 'lid.3mf',
    meta: {},
    tags: [],
    path: null,
    path_hash: null,
    created_at: '2026-01-01T00:00:00',
    updated_at: '2026-01-01T00:00:00',
  }

  it('shows a toast when no 3mf master is selected', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add master/i }))
    await userEvent.click(screen.getByRole('button', { name: 'Add master' }))
    expect(screen.getByText('Select a 3mf master first')).toBeInTheDocument()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('shows a toast when the selected 3mf master is already referenced', async () => {
    mockGetProjectBuildPlan.mockResolvedValue(partWithReference())
    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(type === 'SlicedFile' ? [slicedFileFixture] : []),
    )

    const { container } = renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add master/i }))

    expect(screen.queryByRole('option', { name: 'lid.3mf' })).not.toBeInTheDocument()

    const fileInput = container.querySelector(
      'input[type="file"][accept=".3mf,.chitubox,.lys"]',
    ) as HTMLInputElement
    await userEvent.upload(fileInput, new File(['3mf'], 'lid.3mf'))
    await userEvent.click(screen.getByRole('button', { name: 'Add master' }))

    expect(
      screen.getByText('This 3mf master is already referenced by the part'),
    ).toBeInTheDocument()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('submits a new 3mf master reference only once while the request is pending', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      ...partWithReference(),
      parts: [
        {
          ...partWithReference().parts[0],
          sliced_file_references: [],
        },
      ],
    })
    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(type === 'SlicedFile' ? [slicedFileFixture] : []),
    )
    let resolveCreateEdge: ((value: { id: string }) => void) | undefined
    mockCreateEdge.mockImplementation(
      () =>
        new Promise<{ id: string }>((resolve) => {
          resolveCreateEdge = resolve
        }),
    )

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add master/i }))
    await userEvent.selectOptions(screen.getByRole('combobox'), 'slice-1')
    await userEvent.dblClick(screen.getByRole('button', { name: 'Add master' }))

    expect(mockCreateEdge).toHaveBeenCalledTimes(1)
    expect(screen.getByRole('button', { name: 'Add master' })).toBeDisabled()

    resolveCreateEdge?.({ id: 'edge-new' })
    await waitFor(() => expect(mockGetProjectBuildPlan).toHaveBeenCalledTimes(2))
  })

  it('shows a toast when adding a 3mf master reference fails', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })
    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(type === 'SlicedFile' ? [slicedFileFixture] : []),
    )
    mockCreateEdge.mockRejectedValue(new Error('server error'))

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add master/i }))
    await userEvent.selectOptions(screen.getByRole('combobox'), 'slice-1')
    await userEvent.click(screen.getByRole('button', { name: 'Add master' }))

    await waitFor(() =>
      expect(screen.getByText('Failed to reference 3mf master')).toBeInTheDocument(),
    )
  })

  it('shows a toast when removing a 3mf master reference fails', async () => {
    mockGetProjectBuildPlan.mockResolvedValue(partWithReference())
    mockGetEdges.mockImplementation((fromId?: string) => {
      if (fromId === undefined || fromId === 'part-1') {
        return Promise.resolve([
          {
            id: 'ref-edge-1',
            from_id: 'part-1',
            to_id: 'slice-1',
            edge_type: 'REFERENCES',
            props: {},
          },
        ])
      }
      return Promise.resolve([])
    })
    mockDeleteEdge.mockRejectedValue(new Error('server error'))

    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(
      screen.getByRole('button', { name: 'Remove master reference lid.3mf' }),
    )

    await waitFor(() =>
      expect(
        screen.getByText('Failed to remove 3mf master reference'),
      ).toBeInTheDocument(),
    )
  })

  it('shows a toast when registering a browsed SlicedFile master fails', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })
    mockGetNodes.mockResolvedValue([])
    mockCreateNode.mockRejectedValue(new Error('server error'))

    const { container } = renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /\+ add master/i }))

    const fileInput = container.querySelector(
      'input[type="file"][accept=".3mf,.chitubox,.lys"]',
    ) as HTMLInputElement
    await userEvent.upload(fileInput, new File(['3mf'], 'unmatched.3mf'))
    await userEvent.click(
      await screen.findByRole('button', { name: 'Register as new SlicedFile' }),
    )

    await waitFor(() =>
      expect(screen.getByText('Failed to register SlicedFile')).toBeInTheDocument(),
    )
  })
})

// ---------------------------------------------------------------------------
// Cascade-warning cancel
// ---------------------------------------------------------------------------

describe('ProjectDetail — cascade-warning cancel', () => {
  it('cancels out of the cascade warning back to the plain delete confirm', async () => {
    mockGetProjectBuildPlan.mockResolvedValue({
      project_id: project.id,
      project_label: project.label,
      total_parts: 1,
      complete_parts: 0,
      total_boards: 0,
      complete_boards: 0,
      parts: [
        {
          part_id: 'part-1',
          part_label: 'Lid',
          description: '',
          notes: '',
          total_boards: 0,
          complete_boards: 0,
          sliced_file_references: [],
          boards: [],
        },
      ],
    })

    renderDetail()
    await waitFor(() => screen.getByText('Hydroponic Tower'))
    await userEvent.click(screen.getByRole('button', { name: /delete project/i }))
    await userEvent.click(screen.getByRole('button', { name: /^confirm$/i }))
    expect(screen.getByText(/permanently remove all build parts/i)).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /^cancel$/i }))

    expect(
      screen.queryByText(/permanently remove all build parts/i),
    ).not.toBeInTheDocument()
    expect(screen.getByText(/this cannot be undone/i)).toBeInTheDocument()
    expect(mockDeleteProject).not.toHaveBeenCalled()
  })
})

// ---------------------------------------------------------------------------
// Stale state across navigation
// ---------------------------------------------------------------------------

describe('ProjectDetail — stale state when a reload fails', () => {
  it('resets the build plan summary to defaults when reloading a new project fails', async () => {
    mockGetProjectBuildPlan.mockImplementation((id: string) => {
      if (id === 'proj-0001-0000-0000-000000000000') {
        return Promise.resolve({
          project_id: id,
          project_label: project.label,
          total_parts: 1,
          complete_parts: 1,
          total_boards: 2,
          complete_boards: 2,
          parts: [],
        })
      }
      return Promise.reject(new Error('server error'))
    })

    renderWithNavToSecondProject()
    await waitFor(() => screen.getByText('Boards: 2 / 2 complete'))

    await userEvent.click(screen.getByRole('link', { name: /go to project 2/i }))

    await waitFor(() =>
      expect(screen.getByText('Boards: 0 / 0 complete')).toBeInTheDocument(),
    )
    expect(screen.getByText('Parts: 0 / 0 complete')).toBeInTheDocument()
    // The project heading is untouched by the failed reload — it's stale
    // rather than blank because the component only resets a specific subset
    // of state when the route id changes.
    expect(screen.getByText('Hydroponic Tower')).toBeInTheDocument()

    // With buildPlan null (reset by the id change, never repopulated by the
    // failed reload), confirming delete must treat "no build plan" the same
    // as an empty one and skip the cascade warning entirely.
    await userEvent.click(screen.getByRole('button', { name: /delete project/i }))
    await userEvent.click(screen.getByRole('button', { name: /^confirm$/i }))
    await waitFor(() =>
      expect(mockDeleteProject).toHaveBeenCalledWith(
        'proj-0002-0000-0000-000000000000',
      ),
    )
  })
})

describe('ProjectDetail GCode board provenance', () => {
  const gcodeFile = {
    id: 'gcode-1',
    type: 'GCodeFile' as const,
    label: 'lid.gcode',
    meta: {},
    tags: [],
    path: null,
    path_hash: null,
    created_at: '2026-01-01T00:00:00',
    updated_at: '2026-01-01T00:00:00',
  }
  const part = (references: { id: string; label: string; path: null }[]) => ({
    part_id: 'part-1',
    part_label: 'Lid',
    description: '',
    notes: '',
    total_boards: 0,
    complete_boards: 0,
    sliced_file_references: references,
    boards: [],
  })
  const planWith = (references: { id: string; label: string; path: null }[]) => ({
    project_id: project.id,
    project_label: project.label,
    total_parts: 1,
    complete_parts: 0,
    total_boards: 0,
    complete_boards: 0,
    parts: [part(references)],
  })

  it('submits a GCode target without source_sliced_file_id when the API can select one master', async () => {
    mockGetProjectBuildPlan.mockResolvedValue(
      planWith([{ id: 'slice-1', label: 'lid.3mf', path: null }]),
    )
    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(type === 'GCodeFile' ? [gcodeFile] : []),
    )
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    expect(mockGetEdges).toHaveBeenCalledTimes(2)
    expect(mockGetNodes).toHaveBeenCalledWith('SlicedFile', 1000, 0)
    expect(mockGetNodes).toHaveBeenCalledWith('GCodeFile', 1000, 0)
    expect(mockGetNodes).toHaveBeenCalledWith(undefined, 1000, 0)
    await userEvent.click(screen.getByRole('button', { name: /add board/i }))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output *' }),
      'gcode-1',
    )
    await userEvent.click(screen.getByRole('button', { name: /^add board$/i }))
    await waitFor(() =>
      expect(mockCreatePlannedBoard).toHaveBeenCalledWith('part-1', {
        target_gcode_file_id: 'gcode-1',
        sequence: 1,
        label: 'lid.gcode',
        meta: { notes: '' },
      }),
    )
  })

  it('requires an explicit producing master when a part has multiple references', async () => {
    mockGetProjectBuildPlan.mockResolvedValue(
      planWith([
        { id: 'slice-1', label: 'lid.3mf', path: null },
        { id: 'slice-2', label: 'lid-v2.3mf', path: null },
      ]),
    )
    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(type === 'GCodeFile' ? [gcodeFile] : []),
    )
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /add board/i }))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output *' }),
      'gcode-1',
    )
    await userEvent.click(screen.getByRole('button', { name: /^add board$/i }))
    expect(screen.getByText('Select the producing 3mf master')).toBeInTheDocument()
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'Producing 3mf master *' }),
      'slice-2',
    )
    await userEvent.click(screen.getByRole('button', { name: /^add board$/i }))
    await waitFor(() =>
      expect(mockCreatePlannedBoard).toHaveBeenCalledWith('part-1', {
        target_gcode_file_id: 'gcode-1',
        source_sliced_file_id: 'slice-2',
        sequence: 1,
        label: 'lid.gcode',
        meta: { notes: '' },
      }),
    )
  })

  it('blocks board submission until the part has a 3mf master reference', async () => {
    mockGetProjectBuildPlan.mockResolvedValue(planWith([]))
    renderDetail()
    await waitFor(() => screen.getByText('Build Plan'))
    await userEvent.click(screen.getByRole('button', { name: /add board/i }))
    expect(
      screen.getByText(
        /Add a 3mf master reference to this part before adding a board/i,
      ),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^add board$/i })).toBeDisabled()
    expect(mockCreatePlannedBoard).not.toHaveBeenCalled()
  })
})
