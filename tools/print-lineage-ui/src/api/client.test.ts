import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createEdge, getNodes, updatePrintExecution } from './client'

const BASE = 'http://localhost:8000'

function response(body: unknown) {
  return {
    ok: true,
    status: 200,
    json: () => Promise.resolve(body),
  } as Response
}

describe('execution edge client', () => {
  const fetchMock = vi.fn()

  beforeEach(() => {
    fetchMock.mockReset()
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => vi.unstubAllGlobals())

  it('creates the canonical SlicedFile-to-GCodeFile export edge', async () => {
    fetchMock.mockResolvedValue(response({ id: 'edge-1' }))

    await createEdge({
      from_id: 'slice-1',
      to_id: 'gcode-1',
      edge_type: 'EXPORTED_TO',
    })

    expect(fetchMock).toHaveBeenCalledWith(`${BASE}/edges`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        from_id: 'slice-1',
        to_id: 'gcode-1',
        edge_type: 'EXPORTED_TO',
      }),
    })
  })

  it('atomically updates a print execution source and metadata', async () => {
    const body = {
      gcode_file_id: 'gcode-2',
      label: 'Replacement print',
      meta: { result: 'partial' as const, notes: 'Restarted after layer shift' },
    }
    const result = {
      print: { id: 'print-1' },
      printed_as_edge: { id: 'execution-2' },
    }
    fetchMock.mockResolvedValue(response(result))

    await expect(updatePrintExecution('print-1', body)).resolves.toEqual(result)

    expect(fetchMock).toHaveBeenCalledWith(`${BASE}/prints/print-1/execution`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  })

  it('supports explicit node limits and offsets for paginated detail-page loaders', async () => {
    fetchMock.mockResolvedValue(response([]))

    await getNodes('GCodeFile', 1000, 1000)
    await getNodes(undefined, 1000, 2000)

    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      `${BASE}/nodes?type=GCodeFile&limit=1000&offset=1000`,
      {
        method: 'GET',
        headers: {},
        body: undefined,
      },
    )
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      `${BASE}/nodes?limit=1000&offset=2000`,
      {
        method: 'GET',
        headers: {},
        body: undefined,
      },
    )
  })
})
