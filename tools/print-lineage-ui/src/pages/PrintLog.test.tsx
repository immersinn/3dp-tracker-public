import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation, useNavigate } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { Edge, Node, PlannedBoardLogContext } from '../api/client'
import { request } from '../api/transport'
import ToastContainer from '../components/Toast'
import { ToastProvider } from '../context/ToastContext'
import PrintLog from './PrintLog'

const mockGetNodes = vi.fn()
const mockGetEdges = vi.fn()
const mockGetProjects = vi.fn()
const mockGetPlannedBoardLogContext = vi.fn()
const mockCreateNode = vi.fn()
const mockCreateEdge = vi.fn()
const mockUpdateNode = vi.fn()
const mockUpdatePrintExecution = vi.fn()
const mockDeleteEdge = vi.fn()

vi.mock('../api/client', () => ({
  getNodes: (...args: unknown[]) => mockGetNodes(...args),
  getEdges: () => mockGetEdges(),
  getProjects: () => mockGetProjects(),
  getPlannedBoardLogContext: (...args: unknown[]) =>
    mockGetPlannedBoardLogContext(...args),
  createNode: (...args: unknown[]) => mockCreateNode(...args),
  createEdge: (...args: unknown[]) => mockCreateEdge(...args),
  updateNode: (...args: unknown[]) => mockUpdateNode(...args),
  updatePrintExecution: (...args: unknown[]) => mockUpdatePrintExecution(...args),
  deleteEdge: (...args: unknown[]) => mockDeleteEdge(...args),
}))

const node = (overrides: Partial<Node>): Node => ({
  id: 'node',
  type: 'Print',
  label: 'node',
  meta: {},
  tags: [],
  path: null,
  path_hash: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  ...overrides,
})
const master = node({ id: 'master-1', type: 'SlicedFile', label: 'plate.3mf' })
const gcode = node({ id: 'gcode-1', type: 'GCodeFile', label: 'plate.gcode' })
const actualGcode = node({
  id: 'gcode-actual',
  type: 'GCodeFile',
  label: 'actual-attempt.gcode',
})
const secondGcode = node({
  id: 'gcode-2',
  type: 'GCodeFile',
  label: 'replacement.gcode',
})
const project = node({ id: 'project-1', type: 'Project', label: 'Project One' })
const secondProject = node({
  id: 'project-2',
  type: 'Project',
  label: 'Project Two',
})
const plannedBoard = node({
  id: 'board-1',
  type: 'PlannedBoard',
  label: 'Plate board',
})
const spool = node({
  id: 'spool-1',
  type: 'FilamentSpool',
  label: 'Blue PLA',
})
const secondSpool = node({
  id: 'spool-2',
  type: 'FilamentSpool',
  label: 'Red PETG',
})
const print = node({
  id: 'print-1',
  type: 'Print',
  label: 'Plate print',
  meta: { date: '2026-06-16', result: 'success' },
})

function RouteLocation() {
  return <output data-testid="route-location">{useLocation().pathname}</output>
}

const edge = (overrides: Partial<Edge>): Edge => ({
  id: 'edge',
  from_id: 'from',
  to_id: 'to',
  edge_type: 'PRINTED_AS',
  props: {},
  ...overrides,
})

function renderLog(route = '/prints') {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <ToastProvider>
        <PrintLog />
        <RouteLocation />
        <ToastContainer />
      </ToastProvider>
    </MemoryRouter>,
  )
}

function renderLogWithRouteReset(route: string) {
  function RouteReset() {
    const navigate = useNavigate()
    return <button onClick={() => navigate('/prints')}>Reset route</button>
  }

  return render(
    <MemoryRouter initialEntries={[route]}>
      <ToastProvider>
        <PrintLog />
        <RouteReset />
        <RouteLocation />
        <ToastContainer />
      </ToastProvider>
    </MemoryRouter>,
  )
}

function setGraph({
  prints = [],
  plannedBoards = [],
  slicedFiles = [master],
  gcodes = [gcode],
  spools = [],
  projects = [],
  edges = [],
}: {
  prints?: Node[]
  plannedBoards?: Node[]
  slicedFiles?: Node[]
  gcodes?: Node[]
  spools?: Node[]
  projects?: Node[]
  edges?: Edge[]
} = {}) {
  mockGetNodes.mockImplementation((type: string) =>
    Promise.resolve(
      type === 'Print'
        ? prints
        : type === 'PlannedBoard'
          ? plannedBoards
          : type === 'SlicedFile'
            ? slicedFiles
            : type === 'GCodeFile'
              ? gcodes
              : type === 'FilamentSpool'
                ? spools
                : [],
    ),
  )
  mockGetProjects.mockResolvedValue(projects)
  mockGetEdges.mockResolvedValue(edges)
}

function lastSpoolSelect() {
  return screen.getByText('Filament spools').parentElement!.querySelector('select')!
}

beforeEach(() => {
  vi.clearAllMocks()
  setGraph()
  mockGetPlannedBoardLogContext.mockResolvedValue({
    planned_board_id: 'board-1',
    planned_board_label: 'Plate board',
    project_id: null,
    project_label: null,
    build_part_id: null,
    build_part_label: null,
    gcode_file_id: 'gcode-1',
    gcode_file_label: 'plate.gcode',
    gcode_file_path: null,
  })
  mockCreateNode.mockResolvedValue(node({ id: 'print-new', type: 'Print' }))
  mockCreateEdge.mockResolvedValue({ id: 'edge-new' })
  mockUpdateNode.mockResolvedValue(print)
  mockUpdatePrintExecution.mockResolvedValue({
    print,
    printed_as_edge: edge({ id: 'execution' }),
  })
  mockDeleteEdge.mockResolvedValue(undefined)
})

describe('PrintLog API transport', () => {
  it('propagates network failures before the print log can receive a response', async () => {
    const error = new Error('offline')
    const fetchMock = vi.fn().mockRejectedValue(error)
    vi.stubGlobal('fetch', fetchMock)

    try {
      await expect(request('GET', '/prints')).rejects.toBe(error)
      expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/prints', {
        method: 'GET',
        headers: {},
        body: undefined,
      })
    } finally {
      vi.unstubAllGlobals()
    }
  })
})

describe('PrintLog GCode execution provenance', () => {
  it('records GCodeFile -> Print rather than using a SlicedFile execution target', async () => {
    renderLog()
    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output' }),
      'gcode-1',
    )
    await userEvent.type(screen.getAllByPlaceholderText('0')[0], '1')
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

    await waitFor(() =>
      expect(mockCreateEdge).toHaveBeenCalledWith({
        from_id: 'gcode-1',
        to_id: 'print-new',
        edge_type: 'PRINTED_AS',
      }),
    )
  })

  it('displays GCode output and master context using loaded graph data without N+1 requests', async () => {
    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(
        type === 'Print'
          ? [print]
          : type === 'SlicedFile'
            ? [master]
            : type === 'GCodeFile'
              ? [gcode]
              : [],
      ),
    )
    mockGetEdges.mockResolvedValue([
      {
        id: 'printed',
        from_id: 'gcode-1',
        to_id: 'print-1',
        edge_type: 'PRINTED_AS',
        props: {},
      },
      {
        id: 'exported',
        from_id: 'master-1',
        to_id: 'gcode-1',
        edge_type: 'EXPORTED_TO',
        props: {},
      },
    ] satisfies Edge[])
    renderLog()
    expect(await screen.findByText('GCode output: plate.gcode')).toBeInTheDocument()
    expect(screen.getByText('3mf master: plate.3mf')).toBeInTheDocument()
    expect(mockGetEdges).toHaveBeenCalledTimes(1)
  })

  it('loads GCode and SlicedFile inventories beyond the first page', async () => {
    const fullPage = (type: 'GCodeFile' | 'SlicedFile', prefix: string): Node[] =>
      Array.from({ length: 1000 }, (_, index) =>
        node({
          id: `${prefix}-${index}`,
          type,
          label: `${prefix}-${index}`,
        }),
      )
    const laterGCode = node({
      id: 'gcode-page-two',
      type: 'GCodeFile',
      label: 'page-two-output.gcode',
    })
    const laterMaster = node({
      id: 'master-page-two',
      type: 'SlicedFile',
      label: 'page-two-master.3mf',
    })
    const laterPrint = node({
      id: 'print-page-two',
      type: 'Print',
      label: 'Print from page two GCode',
      meta: { date: '2026-06-17', result: 'success' },
    })

    mockGetNodes.mockImplementation((type: string, _limit?: number, offset = 0) => {
      if (type === 'GCodeFile') {
        if (offset === 0) return Promise.resolve(fullPage('GCodeFile', 'gcode'))
        if (offset === 1000) return Promise.resolve([laterGCode])
      }
      if (type === 'SlicedFile') {
        if (offset === 0) return Promise.resolve(fullPage('SlicedFile', 'master'))
        if (offset === 1000) return Promise.resolve([laterMaster])
      }
      return Promise.resolve(type === 'Print' ? [laterPrint] : [])
    })
    mockGetEdges.mockResolvedValue([
      edge({
        id: 'printed-page-two',
        from_id: laterGCode.id,
        to_id: laterPrint.id,
      }),
      edge({
        id: 'exported-page-two',
        from_id: laterMaster.id,
        to_id: laterGCode.id,
        edge_type: 'EXPORTED_TO',
      }),
    ])

    renderLog()

    await waitFor(() => {
      expect(mockGetNodes).toHaveBeenCalledWith('SlicedFile', 1000, 1000)
      expect(mockGetNodes).toHaveBeenCalledWith('GCodeFile', 1000, 1000)
    })
    expect(mockGetNodes).not.toHaveBeenCalledWith('SlicedFile', 1000, 2000)
    expect(mockGetNodes).not.toHaveBeenCalledWith('GCodeFile', 1000, 2000)
    expect(
      await screen.findByText('GCode output: page-two-output.gcode'),
    ).toBeInTheDocument()
    expect(screen.getByText('3mf master: page-two-master.3mf')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    expect(
      screen.getByRole('option', { name: 'page-two-output.gcode' }),
    ).toBeInTheDocument()
  })

  it('locks a planned board to its GCode target', async () => {
    renderLog('/prints?plannedBoardId=board-1')
    const select = await screen.findByRole('combobox', { name: 'GCode output' })
    expect(select).toBeDisabled()
    expect(select).toHaveValue('gcode-1')
  })

  it('uses the planned board target only as the default for a new print', async () => {
    renderLog('/prints?plannedBoardId=board-1')
    const select = await screen.findByRole('combobox', { name: 'GCode output' })

    await userEvent.click(screen.getByRole('button', { name: 'Clear' }))

    expect(select).toBeEnabled()
    expect(select).toHaveValue('')
    await userEvent.selectOptions(select, 'gcode-1')
    expect(select).toHaveValue('gcode-1')
  })

  it('clears planned context when navigating away from a planned-board log route', async () => {
    mockGetPlannedBoardLogContext.mockResolvedValue({
      planned_board_id: plannedBoard.id,
      planned_board_label: plannedBoard.label,
      project_id: null,
      project_label: null,
      build_part_id: null,
      build_part_label: null,
      gcode_file_id: null,
      gcode_file_label: null,
      gcode_file_path: null,
    })
    renderLogWithRouteReset('/prints?plannedBoardId=board-1')

    const sourceSelect = await screen.findByRole('combobox', {
      name: 'GCode output',
    })
    expect(sourceSelect).toBeDisabled()
    expect(sourceSelect).toHaveValue('')

    await userEvent.click(screen.getByRole('button', { name: 'Reset route' }))

    await waitFor(() => expect(sourceSelect).toBeEnabled())
    expect(sourceSelect).toHaveValue('')
  })

  it('closes the form from the Log Print button after opening it', async () => {
    renderLog()

    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    expect(screen.getByRole('heading', { name: 'Log a Print' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))

    expect(
      screen.queryByRole('heading', { name: 'Log a Print' }),
    ).not.toBeInTheDocument()
  })

  it('ignores planned-board context that resolves after an edit opens', async () => {
    let resolveContext: ((context: PlannedBoardLogContext) => void) | undefined
    const context = new Promise<PlannedBoardLogContext>((resolve) => {
      resolveContext = resolve
    })
    mockGetPlannedBoardLogContext.mockReturnValueOnce(context)
    setGraph({ prints: [print], gcodes: [gcode] })
    renderLog('/prints?plannedBoardId=board-1')

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    resolveContext!({
      planned_board_id: plannedBoard.id,
      planned_board_label: 'Late board',
      project_id: null,
      project_label: null,
      build_part_id: null,
      build_part_label: null,
      gcode_file_id: gcode.id,
      gcode_file_label: gcode.label,
      gcode_file_path: null,
    })
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(screen.getByRole('heading', { name: 'Edit Print' })).toBeInTheDocument()
    expect(screen.queryByText('Late board')).not.toBeInTheDocument()
  })

  it.each(['fail', 'partial'] as const)(
    'allows changing the recorded GCode execution source when editing a %s planned print',
    async (result) => {
      const attemptedPrint = node({
        id: `print-${result}`,
        type: 'Print',
        label: `${result} attempt`,
        meta: {
          date: '2026-06-16',
          result,
          actual_time_s: 300,
          notes: 'before edit',
        },
      })
      setGraph({
        prints: [attemptedPrint],
        plannedBoards: [plannedBoard],
        gcodes: [gcode, actualGcode, secondGcode],
        edges: [
          edge({
            id: 'execution',
            from_id: actualGcode.id,
            to_id: attemptedPrint.id,
          }),
          edge({
            id: 'plan',
            from_id: attemptedPrint.id,
            to_id: plannedBoard.id,
            edge_type: 'SATISFIES_PLAN',
          }),
          edge({
            id: 'target',
            from_id: plannedBoard.id,
            to_id: gcode.id,
            edge_type: 'TARGETS',
          }),
        ],
      })
      renderLog()

      await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))

      const sourceSelect = screen.getByRole('combobox', { name: 'GCode output' })
      expect(sourceSelect).toBeEnabled()
      expect(sourceSelect).toHaveValue(actualGcode.id)
      await userEvent.selectOptions(sourceSelect, secondGcode.id)
      await userEvent.type(screen.getByRole('textbox', { name: 'Notes' }), ' updated')
      await userEvent.click(screen.getByRole('button', { name: 'Save' }))
      await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

      await waitFor(() =>
        expect(mockUpdatePrintExecution).toHaveBeenCalledWith(
          attemptedPrint.id,
          expect.objectContaining({
            gcode_file_id: secondGcode.id,
            label: attemptedPrint.label,
            meta: expect.objectContaining({ notes: 'before edit updated', result }),
          }),
        ),
      )
      expect(mockDeleteEdge).not.toHaveBeenCalled()
      expect(mockCreateEdge).not.toHaveBeenCalled()
    },
  )

  it.each(['fail', 'partial'] as const)(
    'keeps original data intact when changing a %s planned print to success with mismatched GCode',
    async (result) => {
      const attemptedPrint = node({
        id: `print-${result}-to-success`,
        type: 'Print',
        label: `${result} attempt`,
        meta: {
          date: '2026-06-16',
          result,
          actual_time_s: 300,
        },
      })
      setGraph({
        prints: [attemptedPrint],
        plannedBoards: [plannedBoard],
        gcodes: [gcode, actualGcode, secondGcode],
        edges: [
          edge({
            id: 'execution',
            from_id: actualGcode.id,
            to_id: attemptedPrint.id,
          }),
          edge({
            id: 'plan',
            from_id: attemptedPrint.id,
            to_id: plannedBoard.id,
            edge_type: 'SATISFIES_PLAN',
          }),
          edge({
            id: 'target',
            from_id: plannedBoard.id,
            to_id: gcode.id,
            edge_type: 'TARGETS',
          }),
        ],
      })
      renderLog()

      await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
      const sourceSelect = screen.getByRole('combobox', { name: 'GCode output' })
      await userEvent.selectOptions(sourceSelect, secondGcode.id)
      await userEvent.selectOptions(
        screen.getByRole('combobox', { name: 'Result' }),
        'success',
      )
      expect(sourceSelect).toBeDisabled()

      await userEvent.click(screen.getByRole('button', { name: 'Save' }))
      await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

      expect(
        await screen.findByText(
          'Successful planned prints must use the PlannedBoard GCode target.',
        ),
      ).toBeInTheDocument()
      expect(mockUpdatePrintExecution).not.toHaveBeenCalled()
      expect(mockDeleteEdge).not.toHaveBeenCalled()
      expect(mockCreateEdge).not.toHaveBeenCalled()
      expect(screen.getByRole('heading', { name: 'Edit Print' })).toBeInTheDocument()
      expect(sourceSelect).toHaveValue(secondGcode.id)
    },
  )

  it('uses an explicitly selected PlannedBoard target before marking a failed print successful', async () => {
    const failedPrint = node({
      id: 'print-failed-to-success',
      type: 'Print',
      label: 'Failed attempt',
      meta: {
        date: '2026-06-16',
        result: 'fail',
        actual_time_s: 300,
      },
    })
    setGraph({
      prints: [failedPrint],
      plannedBoards: [plannedBoard],
      gcodes: [gcode, actualGcode],
      edges: [
        edge({
          id: 'execution',
          from_id: actualGcode.id,
          to_id: failedPrint.id,
        }),
        edge({
          id: 'plan',
          from_id: failedPrint.id,
          to_id: plannedBoard.id,
          edge_type: 'SATISFIES_PLAN',
        }),
        edge({
          id: 'target',
          from_id: plannedBoard.id,
          to_id: gcode.id,
          edge_type: 'TARGETS',
        }),
      ],
    })
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output' }),
      gcode.id,
    )
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'Result' }),
      'success',
    )
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

    await waitFor(() =>
      expect(mockUpdatePrintExecution).toHaveBeenCalledWith(
        failedPrint.id,
        expect.objectContaining({
          gcode_file_id: gcode.id,
          meta: expect.objectContaining({ result: 'success' }),
        }),
      ),
    )
    expect(mockDeleteEdge).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('locks a successful planned print to its PlannedBoard GCode target', async () => {
    const successfulPrint = node({
      id: 'print-success',
      type: 'Print',
      label: 'Successful planned print',
      meta: {
        date: '2026-06-16',
        result: 'success',
        actual_time_s: 300,
        notes: 'before edit',
      },
    })
    setGraph({
      prints: [successfulPrint],
      plannedBoards: [plannedBoard],
      gcodes: [gcode, actualGcode, secondGcode],
      edges: [
        edge({
          id: 'execution',
          from_id: gcode.id,
          to_id: successfulPrint.id,
        }),
        edge({
          id: 'plan',
          from_id: successfulPrint.id,
          to_id: plannedBoard.id,
          edge_type: 'SATISFIES_PLAN',
        }),
        edge({
          id: 'target',
          from_id: plannedBoard.id,
          to_id: gcode.id,
          edge_type: 'TARGETS',
        }),
      ],
    })
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))

    const sourceSelect = screen.getByRole('combobox', { name: 'GCode output' })
    expect(sourceSelect).toBeDisabled()
    expect(
      screen.getByText(
        'Successful planned prints must use their PlannedBoard GCode target.',
      ),
    ).toBeInTheDocument()

    sourceSelect.toggleAttribute('disabled', false)
    await userEvent.selectOptions(sourceSelect, secondGcode.id)
    await userEvent.type(screen.getByRole('textbox', { name: 'Notes' }), ' updated')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

    expect(
      await screen.findByText(
        'Successful planned prints must use the PlannedBoard GCode target.',
      ),
    ).toBeInTheDocument()
    expect(mockUpdatePrintExecution).not.toHaveBeenCalled()
    expect(mockDeleteEdge).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('saves a successful planned print without rewriting its matching execution GCode', async () => {
    const successfulPrint = node({
      id: 'print-success-unchanged',
      type: 'Print',
      label: 'Successful planned print',
      meta: {
        date: '2026-06-16',
        result: 'success',
        actual_time_s: 300,
      },
    })
    setGraph({
      prints: [successfulPrint],
      plannedBoards: [plannedBoard],
      gcodes: [gcode],
      projects: [project],
      spools: [spool],
      edges: [
        edge({
          id: 'execution',
          from_id: gcode.id,
          to_id: successfulPrint.id,
        }),
        edge({
          id: 'plan',
          from_id: successfulPrint.id,
          to_id: plannedBoard.id,
          edge_type: 'SATISFIES_PLAN',
        }),
        edge({
          id: 'target',
          from_id: plannedBoard.id,
          to_id: gcode.id,
          edge_type: 'TARGETS',
        }),
        edge({
          id: 'project',
          from_id: successfulPrint.id,
          to_id: project.id,
          edge_type: 'PART_OF',
        }),
        edge({
          id: 'spool',
          from_id: successfulPrint.id,
          to_id: spool.id,
          edge_type: 'USED_SPOOL',
          props: { sequence: 1 },
        }),
      ],
    })
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    await userEvent.type(screen.getByRole('textbox', { name: 'Notes' }), ' verified')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() =>
      expect(mockUpdatePrintExecution).toHaveBeenCalledWith(
        successfulPrint.id,
        expect.objectContaining({
          gcode_file_id: gcode.id,
          meta: expect.objectContaining({ notes: ' verified' }),
        }),
      ),
    )
    expect(mockDeleteEdge).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('handles planned prints with missing execution and planning metadata safely', async () => {
    const incompletePrint = node({
      id: 'print-incomplete',
      type: 'Print',
      label: 'Incomplete print',
      meta: { actual_time_s: 0, planned_time_s: 0 },
    })
    const datedPrint = node({
      id: 'print-dated',
      type: 'Print',
      label: 'Dated print',
      meta: { date: '2026-06-16', result: 'fail' },
    })
    const newerPrint = node({
      id: 'print-newer',
      type: 'Print',
      label: 'Newer print',
      meta: { date: '2026-06-17', result: 'success' },
    })
    setGraph({
      prints: [incompletePrint, datedPrint, newerPrint],
      edges: [
        edge({
          id: 'plan',
          from_id: incompletePrint.id,
          to_id: plannedBoard.id,
          edge_type: 'SATISFIES_PLAN',
        }),
        edge({
          id: 'project',
          from_id: incompletePrint.id,
          to_id: project.id,
          edge_type: 'PART_OF',
        }),
      ],
    })
    renderLog()

    expect(
      await screen.findAllByText('GCode output: unresolved legacy relationship'),
    ).toHaveLength(3)
    expect(screen.getByText(/· —$/)).toBeInTheDocument()
    await userEvent.click(
      screen
        .getByRole('heading', { name: 'Incomplete print' })
        .parentElement!.querySelector('button')!,
    )

    expect(screen.getAllByText('Planned board')).toHaveLength(2)
    expect(screen.getByRole('combobox', { name: 'GCode output' })).toBeDisabled()
  })

  it('adds an execution GCode to an unplanned print atomically', async () => {
    const printWithoutGCode = node({
      id: 'print-without-gcode',
      type: 'Print',
      label: 'Unlinked print',
      meta: { date: '2026-06-16', result: 'fail', actual_time_s: 300 },
    })
    setGraph({ prints: [printWithoutGCode], gcodes: [gcode] })
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output' }),
      gcode.id,
    )
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

    await waitFor(() =>
      expect(mockUpdatePrintExecution).toHaveBeenCalledWith(
        printWithoutGCode.id,
        expect.objectContaining({ gcode_file_id: gcode.id }),
      ),
    )
    expect(mockDeleteEdge).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
  })

  it('saves metadata-only print edits and persists project and spool changes', async () => {
    const legacyPrint = node({
      id: 'print-legacy-metadata',
      type: 'Print',
      label: 'Legacy print',
      meta: {
        date: '2026-06-16',
        result: 'fail',
        actual_time_s: 300,
        notes: 'before edit',
      },
    })
    setGraph({
      prints: [legacyPrint],
      projects: [project, secondProject],
      spools: [spool, secondSpool],
      edges: [
        edge({
          id: 'project',
          from_id: legacyPrint.id,
          to_id: project.id,
          edge_type: 'PART_OF',
        }),
        edge({
          id: 'spool',
          from_id: legacyPrint.id,
          to_id: spool.id,
          edge_type: 'USED_SPOOL',
          props: { sequence: 1 },
        }),
      ],
    })
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    expect(screen.getByRole('combobox', { name: 'GCode output' })).toHaveValue('')
    await userEvent.type(screen.getByRole('textbox', { name: 'Notes' }), ' updated')
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'Project' }),
      secondProject.id,
    )
    await userEvent.selectOptions(lastSpoolSelect(), secondSpool.id)
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() =>
      expect(mockUpdateNode).toHaveBeenCalledWith(
        legacyPrint.id,
        expect.objectContaining({
          label: legacyPrint.label,
          meta: expect.objectContaining({ notes: 'before edit updated' }),
        }),
      ),
    )
    expect(mockUpdatePrintExecution).not.toHaveBeenCalled()
    expect(mockDeleteEdge).toHaveBeenCalledWith('project')
    expect(mockDeleteEdge).toHaveBeenCalledWith('spool')
    expect(mockCreateEdge).toHaveBeenCalledWith({
      from_id: legacyPrint.id,
      to_id: secondProject.id,
      edge_type: 'PART_OF',
    })
    expect(mockCreateEdge).toHaveBeenCalledWith({
      from_id: legacyPrint.id,
      to_id: secondSpool.id,
      edge_type: 'USED_SPOOL',
      props: { sequence: 1 },
    })
    expect(mockUpdateNode.mock.invocationCallOrder[0]).toBeLessThan(
      mockDeleteEdge.mock.invocationCallOrder[0],
    )
  })

  it('leaves metadata-only associations untouched when its node update fails', async () => {
    const legacyPrint = node({
      id: 'print-legacy-metadata-failure',
      type: 'Print',
      label: 'Legacy print',
      meta: {
        date: '2026-06-16',
        result: 'fail',
        actual_time_s: 300,
      },
    })
    setGraph({
      prints: [legacyPrint],
      projects: [project, secondProject],
      spools: [spool, secondSpool],
      edges: [
        edge({
          id: 'project',
          from_id: legacyPrint.id,
          to_id: project.id,
          edge_type: 'PART_OF',
        }),
        edge({
          id: 'spool',
          from_id: legacyPrint.id,
          to_id: spool.id,
          edge_type: 'USED_SPOOL',
          props: { sequence: 1 },
        }),
      ],
    })
    mockUpdateNode.mockRejectedValueOnce(new Error('offline'))
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'Project' }),
      secondProject.id,
    )
    await userEvent.selectOptions(lastSpoolSelect(), secondSpool.id)
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(
      await screen.findByText('Failed to save print — please try again'),
    ).toBeInTheDocument()
    expect(mockUpdateNode).toHaveBeenCalledWith(
      legacyPrint.id,
      expect.objectContaining({ label: legacyPrint.label }),
    )
    expect(mockUpdatePrintExecution).not.toHaveBeenCalled()
    expect(mockDeleteEdge).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
    expect(screen.getByRole('heading', { name: 'Edit Print' })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'GCode output' })).toHaveValue('')
    expect(screen.getByRole('combobox', { name: 'Project' })).toHaveValue(
      secondProject.id,
    )
    expect(lastSpoolSelect()).toHaveValue(secondSpool.id)
  })

  it('repairs a missing execution edge for a successful planned print', async () => {
    const successfulPrint = node({
      id: 'print-success-missing-execution',
      type: 'Print',
      label: 'Successful planned print',
      meta: {
        date: '2026-06-16',
        result: 'success',
        actual_time_s: 300,
      },
    })
    setGraph({
      prints: [successfulPrint],
      plannedBoards: [plannedBoard],
      gcodes: [gcode, actualGcode],
      projects: [project],
      spools: [spool],
      edges: [
        edge({
          id: 'plan',
          from_id: successfulPrint.id,
          to_id: plannedBoard.id,
          edge_type: 'SATISFIES_PLAN',
        }),
        edge({
          id: 'target',
          from_id: plannedBoard.id,
          to_id: gcode.id,
          edge_type: 'TARGETS',
        }),
        edge({
          id: 'project',
          from_id: successfulPrint.id,
          to_id: project.id,
          edge_type: 'PART_OF',
        }),
        edge({
          id: 'spool',
          from_id: successfulPrint.id,
          to_id: spool.id,
          edge_type: 'USED_SPOOL',
          props: { sequence: 1 },
        }),
      ],
    })
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    const sourceSelect = screen.getByRole('combobox', { name: 'GCode output' })
    expect(sourceSelect).toHaveValue(gcode.id)
    expect(sourceSelect).toBeDisabled()
    await userEvent.type(screen.getByRole('textbox', { name: 'Notes' }), ' repaired')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() =>
      expect(mockUpdatePrintExecution).toHaveBeenCalledWith(
        successfulPrint.id,
        expect.objectContaining({
          gcode_file_id: gcode.id,
          meta: expect.objectContaining({ notes: ' repaired' }),
        }),
      ),
    )
    expect(mockUpdateNode).not.toHaveBeenCalled()
  })

  it.each(['fail', 'partial'] as const)(
    'leaves a missing execution GCode blank for editable %s planned prints',
    async (result) => {
      const attemptedPrint = node({
        id: `print-${result}-missing-execution`,
        type: 'Print',
        label: `${result} planned print`,
        meta: {
          date: '2026-06-16',
          result,
          actual_time_s: 300,
        },
      })
      setGraph({
        prints: [attemptedPrint],
        plannedBoards: [plannedBoard],
        gcodes: [gcode, actualGcode],
        edges: [
          edge({
            id: 'plan',
            from_id: attemptedPrint.id,
            to_id: plannedBoard.id,
            edge_type: 'SATISFIES_PLAN',
          }),
          edge({
            id: 'target',
            from_id: plannedBoard.id,
            to_id: gcode.id,
            edge_type: 'TARGETS',
          }),
        ],
      })
      renderLog()

      await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
      const sourceSelect = screen.getByRole('combobox', { name: 'GCode output' })
      expect(sourceSelect).toHaveValue('')
      expect(sourceSelect).toBeEnabled()
      await userEvent.selectOptions(sourceSelect, actualGcode.id)
      await userEvent.click(screen.getByRole('button', { name: 'Save' }))
      await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

      await waitFor(() =>
        expect(mockUpdatePrintExecution).toHaveBeenCalledWith(
          attemptedPrint.id,
          expect.objectContaining({ gcode_file_id: actualGcode.id }),
        ),
      )
      expect(mockUpdateNode).not.toHaveBeenCalled()
    },
  )

  it('preserves an edit and leaves all associations untouched when atomic execution replacement fails', async () => {
    const editablePrint = node({
      id: 'print-save-failure',
      type: 'Print',
      label: 'Save failure',
      meta: {
        date: '2026-06-16',
        result: 'fail',
        actual_time_s: 300,
      },
    })
    setGraph({
      prints: [editablePrint],
      gcodes: [gcode, secondGcode],
      projects: [project, secondProject],
      spools: [spool, secondSpool],
      edges: [
        edge({
          id: 'execution',
          from_id: gcode.id,
          to_id: editablePrint.id,
        }),
        edge({
          id: 'project',
          from_id: editablePrint.id,
          to_id: project.id,
          edge_type: 'PART_OF',
        }),
        edge({
          id: 'spool',
          from_id: editablePrint.id,
          to_id: spool.id,
          edge_type: 'USED_SPOOL',
          props: { sequence: 1 },
        }),
      ],
    })
    mockUpdatePrintExecution.mockRejectedValueOnce(new Error('offline'))
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output' }),
      secondGcode.id,
    )
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'Project' }),
      secondProject.id,
    )
    await userEvent.selectOptions(lastSpoolSelect(), secondSpool.id)
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(
      await screen.findByText('Failed to save print — please try again'),
    ).toBeInTheDocument()
    expect(mockUpdatePrintExecution).toHaveBeenCalledWith(
      editablePrint.id,
      expect.objectContaining({ gcode_file_id: secondGcode.id }),
    )
    expect(mockDeleteEdge).not.toHaveBeenCalled()
    expect(mockCreateEdge).not.toHaveBeenCalled()
    expect(screen.getByRole('heading', { name: 'Edit Print' })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'GCode output' })).toHaveValue(
      secondGcode.id,
    )
    expect(screen.getByRole('combobox', { name: 'Project' })).toHaveValue(
      secondProject.id,
    )
    expect(lastSpoolSelect()).toHaveValue(secondSpool.id)
  })

  it('updates execution, project, and spool associations for an unplanned print when explicitly changed', async () => {
    const editablePrint = node({
      id: 'print-edit',
      type: 'Print',
      label: 'Editable print',
      meta: {
        date: '2026-06-16',
        result: 'success',
        actual_time_s: 3600,
        planned_time_s: 1800,
      },
    })
    setGraph({
      prints: [editablePrint],
      plannedBoards: [plannedBoard],
      gcodes: [gcode, secondGcode],
      spools: [spool, secondSpool],
      projects: [project, secondProject],
      edges: [
        edge({ id: 'execution', from_id: gcode.id, to_id: editablePrint.id }),
        edge({
          id: 'project',
          from_id: editablePrint.id,
          to_id: project.id,
          edge_type: 'PART_OF',
        }),
        edge({
          id: 'spool',
          from_id: editablePrint.id,
          to_id: spool.id,
          edge_type: 'USED_SPOOL',
          props: { sequence: 1 },
        }),
      ],
    })
    renderLog()

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    await userEvent.clear(screen.getByRole('textbox', { name: 'Label' }))
    await userEvent.type(
      screen.getByRole('textbox', { name: 'Label' }),
      'Updated print',
    )
    fireEvent.change(screen.getByLabelText('Date *'), {
      target: { value: '2026-06-17' },
    })
    await userEvent.type(screen.getByRole('textbox', { name: 'Printer' }), 'X1C')
    const [, , plannedHours, plannedMinutes] = screen.getAllByPlaceholderText('0')
    fireEvent.change(plannedHours, { target: { value: '2' } })
    fireEvent.change(plannedMinutes, { target: { value: '15' } })
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'GCode output' }),
      secondGcode.id,
    )
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: 'Project' }),
      secondProject.id,
    )
    await userEvent.selectOptions(lastSpoolSelect(), secondSpool.id)
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() =>
      expect(mockUpdatePrintExecution).toHaveBeenCalledWith(
        editablePrint.id,
        expect.objectContaining({
          gcode_file_id: secondGcode.id,
          label: 'Updated print',
          meta: expect.objectContaining({
            date: '2026-06-17',
            printer: 'X1C',
            planned_time_s: 8100,
          }),
        }),
      ),
    )
    expect(mockDeleteEdge).toHaveBeenNthCalledWith(1, 'project')
    expect(mockDeleteEdge).toHaveBeenNthCalledWith(2, 'spool')
    expect(mockCreateEdge).not.toHaveBeenCalledWith(
      expect.objectContaining({ edge_type: 'PRINTED_AS' }),
    )
    expect(mockCreateEdge).toHaveBeenCalledWith({
      from_id: editablePrint.id,
      to_id: secondProject.id,
      edge_type: 'PART_OF',
    })
    expect(mockCreateEdge).toHaveBeenCalledWith({
      from_id: editablePrint.id,
      to_id: secondSpool.id,
      edge_type: 'USED_SPOOL',
      props: { sequence: 1 },
    })
    expect(screen.getByTestId('route-location')).toHaveTextContent('/prints')
  })

  it('creates a planned print with its context defaults and selected spool', async () => {
    setGraph({ spools: [spool], projects: [project] })
    mockGetPlannedBoardLogContext.mockResolvedValue({
      planned_board_id: plannedBoard.id,
      planned_board_label: plannedBoard.label,
      project_id: project.id,
      project_label: project.label,
      build_part_id: 'part-1',
      build_part_label: 'Bracket',
      gcode_file_id: gcode.id,
      gcode_file_label: gcode.label,
      gcode_file_path: null,
    })
    renderLog('/prints?plannedBoardId=board-1')

    await screen.findByText('Part: Bracket')
    await userEvent.click(screen.getByRole('button', { name: '+ Add spool' }))
    await userEvent.selectOptions(lastSpoolSelect(), spool.id)
    await userEvent.type(screen.getAllByPlaceholderText('0')[0], '1')
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))

    await waitFor(() =>
      expect(mockCreateNode).toHaveBeenCalledWith(
        expect.objectContaining({
          type: 'Print',
          meta: expect.objectContaining({ actual_time_s: 3600 }),
        }),
      ),
    )
    expect(mockCreateEdge).toHaveBeenCalledWith({
      from_id: gcode.id,
      to_id: 'print-new',
      edge_type: 'PRINTED_AS',
    })
    expect(mockCreateEdge).toHaveBeenCalledWith({
      from_id: 'print-new',
      to_id: project.id,
      edge_type: 'PART_OF',
    })
    expect(mockCreateEdge).toHaveBeenCalledWith({
      from_id: 'print-new',
      to_id: plannedBoard.id,
      edge_type: 'SATISFIES_PLAN',
    })
    expect(mockCreateEdge).toHaveBeenCalledWith({
      from_id: 'print-new',
      to_id: spool.id,
      edge_type: 'USED_SPOOL',
      props: { sequence: 1 },
    })
  })

  it('returns to the contextual project only after every create mutation succeeds', async () => {
    let resolveSpoolEdge: (() => void) | undefined
    setGraph({ spools: [spool], projects: [project] })
    mockGetPlannedBoardLogContext.mockResolvedValue({
      planned_board_id: plannedBoard.id,
      planned_board_label: plannedBoard.label,
      project_id: project.id,
      project_label: project.label,
      build_part_id: null,
      build_part_label: null,
      gcode_file_id: gcode.id,
      gcode_file_label: gcode.label,
      gcode_file_path: null,
    })
    mockCreateEdge.mockImplementation(() =>
      mockCreateEdge.mock.calls.length === 4
        ? new Promise<void>((resolve) => {
            resolveSpoolEdge = resolve
          })
        : Promise.resolve({ id: 'edge-new' }),
    )
    renderLog('/prints?plannedBoardId=board-1')

    await screen.findByText(plannedBoard.label)
    await userEvent.click(screen.getByRole('button', { name: '+ Add spool' }))
    await userEvent.selectOptions(lastSpoolSelect(), spool.id)
    await userEvent.type(screen.getAllByPlaceholderText('0')[0], '1')
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))

    await waitFor(() => expect(mockCreateEdge).toHaveBeenCalledTimes(4))
    expect(screen.getByTestId('route-location')).toHaveTextContent('/prints')
    resolveSpoolEdge!()
    await waitFor(() =>
      expect(screen.getByTestId('route-location')).toHaveTextContent(
        `/projects/${project.id}`,
      ),
    )
  })

  it('retains a failed contextual create in Print Log', async () => {
    setGraph({ spools: [spool], projects: [project] })
    mockGetPlannedBoardLogContext.mockResolvedValue({
      planned_board_id: plannedBoard.id,
      planned_board_label: plannedBoard.label,
      project_id: project.id,
      project_label: project.label,
      build_part_id: null,
      build_part_label: null,
      gcode_file_id: gcode.id,
      gcode_file_label: gcode.label,
      gcode_file_path: null,
    })
    mockCreateEdge.mockRejectedValueOnce(new Error('offline'))
    renderLog('/prints?plannedBoardId=board-1')

    await screen.findByText(plannedBoard.label)
    await userEvent.click(screen.getByRole('button', { name: '+ Add spool' }))
    await userEvent.selectOptions(lastSpoolSelect(), spool.id)
    await userEvent.type(screen.getAllByPlaceholderText('0')[0], '1')
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))

    expect(
      await screen.findByText('Failed to log print — please try again'),
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Log a Print' })).toBeInTheDocument()
    expect(screen.getByTestId('route-location')).toHaveTextContent('/prints')
  })

  it('keeps generic creation in Print Log', async () => {
    renderLog()

    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    await userEvent.type(screen.getAllByPlaceholderText('0')[0], '1')
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

    await waitFor(() => expect(mockCreateNode).toHaveBeenCalledTimes(1))
    expect(screen.getByTestId('route-location')).toHaveTextContent('/prints')
  })

  it('keeps planned print edits in Print Log', async () => {
    const plannedPrint = node({
      id: 'print-planned',
      type: 'Print',
      label: 'Planned print',
      meta: { date: '2026-06-16', result: 'success' },
    })
    setGraph({
      prints: [plannedPrint],
      plannedBoards: [plannedBoard],
      gcodes: [gcode],
      projects: [project],
      spools: [spool],
      edges: [
        edge({ id: 'execution', from_id: gcode.id, to_id: plannedPrint.id }),
        edge({
          id: 'project-edge',
          from_id: plannedPrint.id,
          to_id: project.id,
          edge_type: 'PART_OF',
        }),
        edge({
          id: 'plan-edge',
          from_id: plannedPrint.id,
          to_id: plannedBoard.id,
          edge_type: 'SATISFIES_PLAN',
        }),
        edge({
          id: 'target-edge',
          from_id: plannedBoard.id,
          to_id: gcode.id,
          edge_type: 'TARGETS',
        }),
        edge({
          id: 'spool-edge',
          from_id: plannedPrint.id,
          to_id: spool.id,
          edge_type: 'USED_SPOOL',
        }),
      ],
    })
    renderLog('/prints?plannedBoardId=board-1')

    await userEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    await userEvent.type(screen.getAllByPlaceholderText('0')[0], '1')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(mockUpdatePrintExecution).toHaveBeenCalledTimes(1))
    expect(screen.getByTestId('route-location')).toHaveTextContent('/prints')
  })

  it('keeps contextual creation in Print Log without a project target', async () => {
    setGraph({ spools: [spool], projects: [project] })
    renderLog('/prints?plannedBoardId=board-1')

    await screen.findByText(plannedBoard.label)
    await userEvent.click(screen.getByRole('button', { name: '+ Add spool' }))
    await userEvent.selectOptions(lastSpoolSelect(), spool.id)
    await userEvent.type(screen.getAllByPlaceholderText('0')[0], '1')
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

    await waitFor(() => expect(mockCreateNode).toHaveBeenCalledTimes(1))
    expect(screen.getByTestId('route-location')).toHaveTextContent('/prints')
  })

  it('requires a positive duration and allows cancelling or confirming missing associations', async () => {
    renderLog()
    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))
    expect(screen.getByText('Print time is required')).toBeInTheDocument()

    await userEvent.type(screen.getAllByPlaceholderText('0')[1], '25')
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))
    expect(
      await screen.findByText(
        /no project, GCode output, filament spool — save anyway/i,
      ),
    ).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(
      screen.queryByRole('button', { name: 'Save anyway' }),
    ).not.toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Log' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))
    await waitFor(() => expect(mockCreateNode).toHaveBeenCalledTimes(1))
  })

  it('rejects malformed time state before saving', async () => {
    renderLog()
    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    const [actualHours, actualMinutes] = screen.getAllByPlaceholderText('0')
    actualHours.setAttribute('type', 'text')
    fireEvent.change(actualHours, { target: { value: 'invalid' } })
    actualMinutes.setAttribute('type', 'text')
    fireEvent.change(actualMinutes, { target: { value: '1' } })

    await userEvent.click(screen.getByRole('button', { name: 'Log' }))
    expect(
      await screen.findByRole('button', { name: 'Save anyway' }),
    ).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    fireEvent.change(actualHours, { target: { value: '1' } })
    actualMinutes.setAttribute('type', 'text')
    fireEvent.change(actualMinutes, { target: { value: 'invalid' } })
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))

    expect(
      await screen.findByRole('button', { name: 'Save anyway' }),
    ).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    actualHours.setAttribute('type', 'text')
    fireEvent.change(actualHours, { target: { value: 'invalid' } })
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))

    expect(screen.getByText('Print time is required')).toBeInTheDocument()
  })

  it('reports a failure when logging a new print cannot be saved', async () => {
    mockCreateNode.mockRejectedValueOnce(new Error('offline'))
    renderLog()

    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    await userEvent.type(screen.getAllByPlaceholderText('0')[0], '1')
    await userEvent.click(screen.getByRole('button', { name: 'Log' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Save anyway' }))

    expect(
      await screen.findByText('Failed to log print — please try again'),
    ).toBeInTheDocument()
  })

  it('distinguishes indexed spools in every selector row without suffixing legacy spools', async () => {
    const firstIndexedSpool = node({
      id: 'spool-indexed-1',
      type: 'FilamentSpool',
      label: 'Bambu PLA White',
      meta: { spool_index: 1 },
    })
    const secondIndexedSpool = node({
      id: 'spool-indexed-2',
      type: 'FilamentSpool',
      label: 'Bambu PLA White',
      meta: { spool_index: 2 },
    })
    const legacySpool = node({
      id: 'spool-legacy',
      type: 'FilamentSpool',
      label: 'Legacy PLA',
    })
    const zeroIndexedSpool = node({
      id: 'spool-indexed-0',
      type: 'FilamentSpool',
      label: 'Zero-indexed PLA',
      meta: { spool_index: 0 },
    })
    const negativeIndexedSpool = node({
      id: 'spool-indexed-negative',
      type: 'FilamentSpool',
      label: 'Negative-indexed PLA',
      meta: { spool_index: -1 },
    })
    setGraph({
      spools: [
        firstIndexedSpool,
        secondIndexedSpool,
        legacySpool,
        zeroIndexedSpool,
        negativeIndexedSpool,
      ],
    })
    renderLog()

    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    await userEvent.click(screen.getByRole('button', { name: '+ Add spool' }))
    await userEvent.click(screen.getByRole('button', { name: '+ Add spool' }))

    expect(screen.getAllByRole('option', { name: 'Bambu PLA White #1' })).toHaveLength(
      2,
    )
    expect(screen.getAllByRole('option', { name: 'Bambu PLA White #2' })).toHaveLength(
      2,
    )
    expect(screen.getAllByRole('option', { name: 'Legacy PLA' })).toHaveLength(2)
    expect(screen.getAllByRole('option', { name: 'Zero-indexed PLA' })).toHaveLength(2)
    expect(
      screen.getAllByRole('option', { name: 'Negative-indexed PLA' }),
    ).toHaveLength(2)
  })

  it('renders an inline-created spool with its reloaded server-assigned index', async () => {
    const createdSpool = node({
      id: 'spool-new',
      type: 'FilamentSpool',
      label: 'Prusament PLA Galaxy',
    })
    const reloadedSpool = node({
      ...createdSpool,
      meta: { spool_index: 2 },
    })
    setGraph({ spools: [spool] })
    mockCreateNode.mockResolvedValueOnce(createdSpool)
    renderLog()

    await waitFor(() => expect(mockGetNodes).toHaveBeenCalledWith('FilamentSpool'))
    mockGetNodes.mockImplementationOnce((type: string) =>
      Promise.resolve(type === 'FilamentSpool' ? [spool, reloadedSpool] : []),
    )

    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    await userEvent.click(screen.getByRole('button', { name: '+ New spool' }))
    await userEvent.type(screen.getByPlaceholderText('e.g. Bambu'), 'Prusament')
    await userEvent.type(screen.getByPlaceholderText('PLA / PETG / ASA'), 'PLA')
    await userEvent.type(screen.getByPlaceholderText('e.g. White'), 'Galaxy')
    await userEvent.click(screen.getByRole('button', { name: 'Add spool' }))

    await waitFor(() =>
      expect(mockCreateNode).toHaveBeenCalledWith({
        type: 'FilamentSpool',
        label: 'Prusament PLA Galaxy',
        meta: { brand: 'Prusament', material: 'PLA', color: 'Galaxy' },
      }),
    )
    expect(lastSpoolSelect()).toHaveValue(createdSpool.id)
    expect(
      screen.getByRole('option', { name: 'Prusament PLA Galaxy #2' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: '+ New spool' })).toBeInTheDocument()
  })

  it('removes a selected spool from the form', async () => {
    setGraph({ spools: [spool, secondSpool] })
    renderLog()

    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    await userEvent.click(screen.getByRole('button', { name: '+ Add spool' }))
    await userEvent.click(screen.getByRole('button', { name: '+ Add spool' }))
    const spoolSelects = screen
      .getByText('Filament spools')
      .parentElement!.querySelectorAll('select')
    await userEvent.selectOptions(spoolSelects[0], spool.id)
    await userEvent.selectOptions(spoolSelects[1], secondSpool.id)
    await userEvent.click(screen.getAllByRole('button', { name: 'Remove spool' })[1])

    expect(
      screen.getByText('Filament spools').parentElement!.querySelector('select'),
    ).toHaveValue(spool.id)
  })

  it('reports failures while loading data, loading planned context, and adding a spool', async () => {
    mockGetNodes.mockRejectedValue(new Error('offline'))
    const { unmount: unmountLoadFailure } = renderLog()
    expect(await screen.findByText('Failed to load print log data')).toBeInTheDocument()
    unmountLoadFailure()

    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(type === 'GCodeFile' ? [gcode] : []),
    )
    mockGetPlannedBoardLogContext.mockRejectedValueOnce(new Error('offline'))
    const { unmount } = renderLog('/prints?plannedBoardId=board-1')
    expect(
      await screen.findByText('Failed to load planned board context'),
    ).toBeInTheDocument()
    unmount()

    mockGetPlannedBoardLogContext.mockResolvedValue({
      planned_board_id: 'board-1',
      planned_board_label: 'Plate board',
      project_id: null,
      project_label: null,
      build_part_id: null,
      build_part_label: null,
      gcode_file_id: gcode.id,
      gcode_file_label: gcode.label,
      gcode_file_path: null,
    })
    mockCreateNode.mockRejectedValueOnce(new Error('offline'))
    renderLog()
    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    await userEvent.click(screen.getByRole('button', { name: '+ New spool' }))
    await userEvent.click(screen.getByRole('button', { name: 'Add spool' }))
    expect(await screen.findByText('Failed to add spool')).toBeInTheDocument()
  })

  it('matches or registers browsed GCode output files', async () => {
    const registeredGcode = node({
      id: 'gcode-registered',
      type: 'GCodeFile',
      label: 'new-output.gcode',
    })
    setGraph({ gcodes: [gcode] })
    mockCreateNode.mockResolvedValueOnce(registeredGcode)
    const { container } = renderLog()
    await userEvent.click(screen.getByRole('button', { name: '+ Log Print' }))
    const fileInput = container.querySelector<HTMLInputElement>('input[type="file"]')!

    await userEvent.upload(fileInput, new File(['gcode'], 'PLATE.GCODE'))
    expect(screen.getByRole('combobox', { name: 'GCode output' })).toHaveValue(gcode.id)
    expect(screen.getByText(/PLATE\.GCODE matched/i)).toBeInTheDocument()

    mockGetNodes.mockImplementation((type: string) =>
      Promise.resolve(type === 'GCodeFile' ? [gcode, registeredGcode] : []),
    )
    await userEvent.upload(fileInput, new File(['gcode'], 'new-output.gcode'))
    await userEvent.click(
      screen.getByRole('button', { name: 'Register as new GCodeFile' }),
    )
    await waitFor(() =>
      expect(mockCreateNode).toHaveBeenCalledWith({
        type: 'GCodeFile',
        label: 'new-output.gcode',
        meta: {},
      }),
    )
    expect(screen.getByRole('combobox', { name: 'GCode output' })).toHaveValue(
      registeredGcode.id,
    )

    mockCreateNode.mockRejectedValueOnce(new Error('offline'))
    await userEvent.upload(fileInput, new File(['gcode'], 'failed-output.gcode'))
    await userEvent.click(
      screen.getByRole('button', { name: 'Register as new GCodeFile' }),
    )
    expect(await screen.findByText('Failed to register GCodeFile')).toBeInTheDocument()
  })

  it('shows all execution provenance states and sorts print cards by date', async () => {
    const valid = node({
      id: 'print-valid',
      type: 'Print',
      label: 'Newest',
      meta: { date: '2026-06-17', result: 'success', notes: 'Documented' },
    })
    const ambiguous = node({
      id: 'print-ambiguous',
      type: 'Print',
      label: 'Middle',
      meta: { date: '2026-06-16', result: 'partial' },
    })
    const noMaster = node({
      id: 'print-no-master',
      type: 'Print',
      label: 'Older',
      meta: { date: '2026-06-15', result: 'fail' },
    })
    const legacy = node({
      id: 'print-legacy',
      type: 'Print',
      label: 'Oldest',
      meta: { date: '2026-06-14', result: 'fail' },
    })
    const gcodeTwo = node({
      id: 'gcode-ambiguous',
      type: 'GCodeFile',
      label: 'ambiguous.gcode',
    })
    const gcodeThree = node({
      id: 'gcode-no-master',
      type: 'GCodeFile',
      label: 'unlinked.gcode',
    })
    const secondMaster = node({
      id: 'master-2',
      type: 'SlicedFile',
      label: 'another.3mf',
    })
    setGraph({
      prints: [noMaster, legacy, ambiguous, valid],
      slicedFiles: [master, secondMaster],
      gcodes: [gcode, gcodeTwo, gcodeThree],
      edges: [
        edge({ id: 'valid', from_id: gcode.id, to_id: valid.id }),
        edge({
          id: 'valid-master',
          from_id: master.id,
          to_id: gcode.id,
          edge_type: 'EXPORTED_TO',
        }),
        edge({ id: 'ambiguous', from_id: gcodeTwo.id, to_id: ambiguous.id }),
        edge({
          id: 'ambiguous-master-1',
          from_id: master.id,
          to_id: gcodeTwo.id,
          edge_type: 'EXPORTED_TO',
        }),
        edge({
          id: 'ambiguous-master-2',
          from_id: secondMaster.id,
          to_id: gcodeTwo.id,
          edge_type: 'EXPORTED_TO',
        }),
        edge({ id: 'no-master', from_id: gcodeThree.id, to_id: noMaster.id }),
        edge({ id: 'legacy', from_id: master.id, to_id: legacy.id }),
      ],
    })
    renderLog()

    expect(await screen.findByText('GCode output: plate.gcode')).toBeInTheDocument()
    expect(screen.getByText('3mf master: plate.3mf')).toBeInTheDocument()
    expect(screen.getByText('GCode output: ambiguous.gcode')).toBeInTheDocument()
    expect(screen.getByText('3mf master: ambiguous provenance')).toBeInTheDocument()
    expect(screen.getByText('GCode output: unlinked.gcode')).toBeInTheDocument()
    expect(screen.getByText('3mf master: not recorded')).toBeInTheDocument()
    expect(
      screen.getByText('GCode output: unresolved legacy relationship'),
    ).toBeInTheDocument()
    expect(screen.getByText('Documented')).toBeInTheDocument()
    expect(
      screen
        .getAllByRole('heading', { level: 3 })
        .map((heading) => heading.textContent),
    ).toEqual(['Newest', 'Middle', 'Older', 'Oldest'])
  })
})
