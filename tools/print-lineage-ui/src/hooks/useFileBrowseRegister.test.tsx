import { act, renderHook } from '@testing-library/react'
import type { ChangeEvent } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { createNode, getNodes, type Node } from '../api/client'
import { useFileBrowseRegister } from './useFileBrowseRegister'

vi.mock('../api/client', () => ({
  createNode: vi.fn(),
  getNodes: vi.fn(),
}))

const node: Node = {
  id: 'gcode-1',
  type: 'GCodeFile',
  label: 'plate.gcode',
  meta: {},
  tags: [],
  path: null,
  path_hash: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

function renderBrowseHook(nodes: Node[] = [node]) {
  const onNodesChange = vi.fn()
  const onSelect = vi.fn()
  const onError = vi.fn()
  const result = renderHook(() =>
    useFileBrowseRegister({
      nodeType: 'GCodeFile',
      nodes,
      onNodesChange,
      onSelect,
      onError,
    }),
  )
  return { ...result, onNodesChange, onSelect, onError }
}

function selectFile(
  handleBrowse: ReturnType<typeof renderBrowseHook>['result']['current']['handleBrowse'],
  file?: File,
) {
  const input = document.createElement('input')
  input.type = 'file'
  if (file) {
    Object.defineProperty(input, 'files', { value: [file], configurable: true })
  }
  act(() => handleBrowse({ target: input } as ChangeEvent<HTMLInputElement>))
  return input
}

describe('useFileBrowseRegister', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('ignores an empty file selection', () => {
    const { result, onSelect } = renderBrowseHook()

    selectFile(result.current.handleBrowse)

    expect(result.current.browseState).toEqual({ status: 'idle' })
    expect(onSelect).not.toHaveBeenCalled()
  })

  it('matches filenames case-insensitively and resets the input for reselection', () => {
    const { result, onSelect } = renderBrowseHook()
    const file = new File(['gcode'], 'PLATE.GCODE')

    const input = selectFile(result.current.handleBrowse, file)

    expect(onSelect).toHaveBeenCalledWith(node.id)
    expect(result.current.browseState).toEqual({
      status: 'matched',
      filename: 'PLATE.GCODE',
    })
    expect(input.value).toBe('')

    selectFile(result.current.handleBrowse, file)
    expect(onSelect).toHaveBeenCalledTimes(2)
  })

  it('marks an unmatched file for registration', () => {
    const { result, onSelect } = renderBrowseHook()

    selectFile(result.current.handleBrowse, new File(['gcode'], 'new.gcode'))

    expect(result.current.browseState).toEqual({
      status: 'unmatched',
      filename: 'new.gcode',
    })
    expect(onSelect).not.toHaveBeenCalled()
  })

  it('registers an unmatched file and refreshes candidate nodes', async () => {
    vi.mocked(createNode).mockResolvedValue(node)
    vi.mocked(getNodes).mockResolvedValue([node])
    const { result, onNodesChange, onSelect } = renderBrowseHook([])

    await act(async () => {
      await result.current.handleRegister('plate.gcode')
    })

    expect(createNode).toHaveBeenCalledWith({
      type: 'GCodeFile',
      label: 'plate.gcode',
      meta: {},
    })
    expect(getNodes).toHaveBeenCalledWith('GCodeFile')
    expect(onNodesChange).toHaveBeenCalledWith([node])
    expect(onSelect).toHaveBeenCalledWith(node.id)
    expect(result.current.browseState).toEqual({
      status: 'matched',
      filename: 'plate.gcode',
    })
  })

  it('notifies callers and returns to idle when registration fails', async () => {
    vi.mocked(createNode).mockRejectedValue(new Error('network unavailable'))
    const { result, onError, onSelect } = renderBrowseHook([])

    await act(async () => {
      await result.current.handleRegister('plate.gcode')
    })

    expect(onError).toHaveBeenCalledWith('Failed to register GCodeFile')
    expect(onSelect).not.toHaveBeenCalled()
    expect(result.current.browseState).toEqual({ status: 'idle' })
  })

  it('resets browse state on request', () => {
    const { result } = renderBrowseHook()

    selectFile(result.current.handleBrowse, new File(['gcode'], 'new.gcode'))
    act(() => result.current.reset())

    expect(result.current.browseState).toEqual({ status: 'idle' })
  })
})
