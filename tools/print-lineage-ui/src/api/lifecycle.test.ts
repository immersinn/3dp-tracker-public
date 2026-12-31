import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  createBuildPart,
  createPlannedBoard,
  deleteProject,
  getPlannedBoardLogContext,
  getProjectBuildPlan,
  swapPlannedBoardOrder,
} from './lifecycle'

const BASE = 'http://localhost:8000'

function jsonResponse(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as Response
}

describe('api/client lifecycle functions', () => {
  let fetchMock: ReturnType<typeof vi.fn>

  beforeEach(() => {
    fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    vi.spyOn(console, 'error').mockImplementation(() => {})
  })

  describe('deleteProject', () => {
    it('sends a DELETE request without a query string by default', async () => {
      fetchMock.mockResolvedValue(jsonResponse(undefined, 204))

      await deleteProject('project-1')

      expect(fetchMock).toHaveBeenCalledWith(`${BASE}/nodes/project-1`, {
        method: 'DELETE',
        headers: {},
        body: undefined,
      })
    })

    it('uses the explicit cascade query string when deleting a build plan', async () => {
      fetchMock.mockResolvedValue(jsonResponse(undefined, 204))

      await deleteProject('project-1', true)

      expect(fetchMock).toHaveBeenCalledWith(
        `${BASE}/nodes/project-1?cascade_build_plan=true`,
        {
          method: 'DELETE',
          headers: {},
          body: undefined,
        },
      )
    })

    it('throws a descriptive error when deletion is rejected', async () => {
      fetchMock.mockResolvedValue(jsonResponse({ detail: 'plan incomplete' }, 409))

      await expect(deleteProject('project-1', true)).rejects.toThrow(
        'DELETE /nodes/project-1?cascade_build_plan=true → 409',
      )
    })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  describe('swapPlannedBoardOrder', () => {
    it('sends a PATCH with the board ids as a JSON body', async () => {
      const edges = [
        {
          id: 'edge-1',
          from_id: 'a',
          to_id: 'b',
          edge_type: 'REQUIRES_BOARD',
          props: {},
        },
      ]
      fetchMock.mockResolvedValue(jsonResponse(edges))

      const result = await swapPlannedBoardOrder('part-1', 'board-a', 'board-b')

      expect(fetchMock).toHaveBeenCalledWith(`${BASE}/build-parts/part-1/board-order`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ board_id: 'board-a', adjacent_board_id: 'board-b' }),
      })
      expect(result).toEqual(edges)
    })

    it('throws a descriptive error when the swap is rejected', async () => {
      fetchMock.mockResolvedValue(jsonResponse({ detail: 'boards not adjacent' }, 400))

      await expect(
        swapPlannedBoardOrder('part-1', 'board-a', 'board-b'),
      ).rejects.toThrow('PATCH /build-parts/part-1/board-order → 400')
    })
  })

  describe('getProjectBuildPlan', () => {
    it('sends a GET request to the project build-plan endpoint', async () => {
      const plan = {
        project_id: 'proj-1',
        project_label: 'Rocket',
        total_parts: 1,
        complete_parts: 0,
        total_boards: 2,
        complete_boards: 1,
        parts: [],
      }
      fetchMock.mockResolvedValue(jsonResponse(plan))

      const result = await getProjectBuildPlan('proj-1')

      expect(fetchMock).toHaveBeenCalledWith(`${BASE}/projects/proj-1/build-plan`, {
        method: 'GET',
        headers: {},
        body: undefined,
      })
      expect(result).toEqual(plan)
    })

    it('throws a descriptive error when the project is not found', async () => {
      fetchMock.mockResolvedValue(jsonResponse({ detail: 'not found' }, 404))

      await expect(getProjectBuildPlan('missing-proj')).rejects.toThrow(
        'GET /projects/missing-proj/build-plan → 404',
      )
    })
  })

  describe('createBuildPart', () => {
    it('sends a single POST that creates the BuildPart and its REALIZED_BY edge atomically', async () => {
      const response = {
        part: {
          id: 'part-1',
          type: 'BuildPart',
          label: 'Lid',
          meta: { description: '', notes: '' },
          tags: [],
          path: null,
          path_hash: null,
          created_at: '2026-01-01T00:00:00',
          updated_at: '2026-01-01T00:00:00',
        },
        realized_by_edge: {
          id: 'edge-1',
          from_id: 'part-1',
          to_id: 'proj-1',
          edge_type: 'REALIZED_BY',
          props: {},
        },
      }
      fetchMock.mockResolvedValue(jsonResponse(response, 201))

      const result = await createBuildPart('proj-1', {
        label: 'Lid',
        meta: { description: '', notes: '' },
      })

      expect(fetchMock).toHaveBeenCalledTimes(1)
      expect(fetchMock).toHaveBeenCalledWith(`${BASE}/projects/proj-1/build-parts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ label: 'Lid', meta: { description: '', notes: '' } }),
      })
      expect(result).toEqual(response)
    })

    it('throws a descriptive error and makes no partial-creation calls when rejected', async () => {
      fetchMock.mockResolvedValue(jsonResponse({ detail: 'Project not found' }, 404))

      await expect(
        createBuildPart('missing-proj', { label: 'Lid', meta: {} }),
      ).rejects.toThrow('POST /projects/missing-proj/build-parts → 404')
      expect(fetchMock).toHaveBeenCalledTimes(1)
    })
  })

  describe('createPlannedBoard', () => {
    it('sends a single POST that creates the PlannedBoard with its REQUIRES_BOARD and TARGETS edges atomically', async () => {
      const response = {
        board: {
          id: 'board-1',
          type: 'PlannedBoard',
          label: 'lid-a_001.gcode',
          meta: { notes: '' },
          tags: [],
          path: null,
          path_hash: null,
          created_at: '2026-01-01T00:00:00',
          updated_at: '2026-01-01T00:00:00',
        },
        requires_board_edge: {
          id: 'edge-req-1',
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
        exported_to_edge: {
          id: 'edge-exported-1',
          from_id: 'slice-1',
          to_id: 'gcode-1',
          edge_type: 'EXPORTED_TO',
          props: {},
        },
      }
      fetchMock.mockResolvedValue(jsonResponse(response, 201))

      const result = await createPlannedBoard('part-1', {
        target_gcode_file_id: 'gcode-1',
        source_sliced_file_id: 'slice-1',
        sequence: 1,
        label: 'lid-a_001.gcode',
        meta: { notes: '' },
      })

      expect(fetchMock).toHaveBeenCalledTimes(1)
      expect(fetchMock).toHaveBeenCalledWith(
        `${BASE}/build-parts/part-1/planned-boards`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            target_gcode_file_id: 'gcode-1',
            source_sliced_file_id: 'slice-1',
            sequence: 1,
            label: 'lid-a_001.gcode',
            meta: { notes: '' },
          }),
        },
      )
      expect(result).toEqual(response)
    })

    it('throws a descriptive error and makes no partial-creation calls when the sequence is taken', async () => {
      fetchMock.mockResolvedValue(
        jsonResponse({ detail: 'BuildPart already has a board at this sequence' }, 409),
      )

      await expect(
        createPlannedBoard('part-1', {
          target_gcode_file_id: 'gcode-1',
          source_sliced_file_id: 'slice-1',
          sequence: 1,
          label: 'lid-a_001.gcode',
          meta: {},
        }),
      ).rejects.toThrow('POST /build-parts/part-1/planned-boards → 409')
      expect(fetchMock).toHaveBeenCalledTimes(1)
    })
  })

  describe('getPlannedBoardLogContext', () => {
    it('sends a GET request to the planned-board log-context endpoint', async () => {
      const context = {
        planned_board_id: 'board-1',
        planned_board_label: 'Board 1',
        project_id: 'proj-1',
        project_label: 'Rocket',
        build_part_id: 'part-1',
        build_part_label: 'Fuselage',
        gcode_file_id: 'gcode-1',
        gcode_file_label: 'fuselage.gcode',
        gcode_file_path: '/data/fuselage.gcode',
      }
      fetchMock.mockResolvedValue(jsonResponse(context))

      const result = await getPlannedBoardLogContext('board-1')

      expect(fetchMock).toHaveBeenCalledWith(
        `${BASE}/planned-boards/board-1/log-context`,
        {
          method: 'GET',
          headers: {},
          body: undefined,
        },
      )
      expect(result).toEqual(context)
    })

    it('throws a descriptive error when the planned board has no GCode target yet', async () => {
      fetchMock.mockResolvedValue(jsonResponse({ detail: 'not ready' }, 409))

      await expect(getPlannedBoardLogContext('board-1')).rejects.toThrow(
        'GET /planned-boards/board-1/log-context → 409',
      )
    })
  })
})
