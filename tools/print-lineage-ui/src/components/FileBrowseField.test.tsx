import { render, screen, fireEvent } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createRef, type ComponentProps } from 'react'
import { describe, expect, it, vi } from 'vitest'

import FileBrowseField from './FileBrowseField'
import type { Node } from '../api/client'
import type { BrowseState } from '../hooks/useFileBrowseRegister'

const options: Node[] = [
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
]

function renderField(overrides: Partial<ComponentProps<typeof FileBrowseField>> = {}) {
  const onChange = vi.fn()
  const onBrowse = vi.fn()
  const onRegister = vi.fn()
  const fileInputRef = createRef<HTMLInputElement>()
  const props = {
    id: 'gcode-select',
    label: 'GCode file',
    accept: '.gcode',
    options,
    value: '',
    onChange,
    browseState: { status: 'idle' } as BrowseState,
    fileInputRef,
    onBrowse,
    onRegister,
    registerLabel: 'Register as new GCodeFile',
    ...overrides,
  }
  render(<FileBrowseField {...props} />)
  return { onChange, onBrowse, onRegister, fileInputRef }
}

describe('FileBrowseField', () => {
  it('renders the label and node options', () => {
    renderField()
    expect(screen.getByText('GCode file')).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'lid-a_001.gcode' })).toBeInTheDocument()
  })

  it('calls onChange when an option is selected', async () => {
    const { onChange } = renderField()
    await userEvent.selectOptions(screen.getByRole('combobox'), 'gcode-1')
    expect(onChange).toHaveBeenCalledWith('gcode-1')
  })

  it('clicking Browse… triggers a click on the hidden file input', async () => {
    const { fileInputRef } = renderField()
    const clickSpy = vi.spyOn(fileInputRef.current as HTMLInputElement, 'click')
    await userEvent.click(screen.getByRole('button', { name: /browse/i }))
    expect(clickSpy).toHaveBeenCalled()
  })

  it('calls onBrowse when a file is selected via the hidden input', () => {
    const { onBrowse, fileInputRef } = renderField()
    const file = new File(['gcode'], 'lid-a_001.gcode')
    fireEvent.change(fileInputRef.current as HTMLInputElement, { target: { files: [file] } })
    expect(onBrowse).toHaveBeenCalled()
  })

  it('shows a matched confirmation when browseState is matched', () => {
    renderField({ browseState: { status: 'matched', filename: 'lid-a_001.gcode' } })
    expect(screen.getByText(/lid-a_001\.gcode matched/i)).toBeInTheDocument()
  })

  it('shows a "not in graph" message with a register link when unmatched', () => {
    renderField({ browseState: { status: 'unmatched', filename: 'new-file.gcode' } })
    expect(screen.getByText(/not in graph/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Register as new GCodeFile' })).toBeInTheDocument()
  })

  it('calls onRegister with the filename when the register link is clicked', async () => {
    const { onRegister } = renderField({
      browseState: { status: 'unmatched', filename: 'new-file.gcode' },
    })
    await userEvent.click(screen.getByRole('button', { name: 'Register as new GCodeFile' }))
    expect(onRegister).toHaveBeenCalledWith('new-file.gcode')
  })

  it('shows a registering indicator while registration is in progress', () => {
    renderField({ browseState: { status: 'registering', filename: 'new-file.gcode' } })
    expect(screen.getByText(/registering/i)).toBeInTheDocument()
  })

  it('does not show the register link while registering (prevents double-click)', () => {
    renderField({ browseState: { status: 'registering', filename: 'new-file.gcode' } })
    expect(screen.queryByRole('button', { name: 'Register as new GCodeFile' })).not.toBeInTheDocument()
  })

  it('locks selection and hides browse state when disabled', () => {
    renderField({
      disabled: true,
      disabledHint: 'Locked to the planned board target.',
      browseState: { status: 'unmatched', filename: 'other.gcode' },
    })

    expect(screen.getByRole('combobox')).toBeDisabled()
    expect(screen.getByText('Locked to the planned board target.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /browse/i })).not.toBeInTheDocument()
    expect(screen.queryByText(/not in graph/i)).not.toBeInTheDocument()
  })
})
