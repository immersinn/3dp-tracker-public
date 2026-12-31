import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it, vi } from 'vitest'

import TagInput from './TagInput'

interface HarnessProps {
  initialValue?: string[]
  existingTags?: string[]
}

function Harness({
  initialValue = [],
  existingTags = ['FDM', 'fdm-tools', 'PETG'],
}: HarnessProps) {
  const [tags, setTags] = useState(initialValue)

  return (
    <>
      <TagInput
        value={tags}
        onChange={setTags}
        existingTags={existingTags}
        label="Project tags"
      />
      <button type="button">Outside</button>
    </>
  )
}

describe('TagInput', () => {
  it('filters suggestions by case-insensitive prefix and hides committed tags', async () => {
    const user = userEvent.setup()
    render(<Harness initialValue={['FDM']} />)

    const input = screen.getByLabelText('Project tags')
    await user.type(input, 'FD')

    expect(screen.queryByRole('option', { name: 'FDM' })).not.toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'fdm-tools' })).toBeInTheDocument()
    expect(screen.queryByRole('option', { name: 'PETG' })).not.toBeInTheDocument()
  })

  it.each([
    ['Space', ' '],
    ['Enter', '{Enter}'],
    ['Tab', '{Tab}'],
  ])('commits trimmed pending text with %s and clears the input', async (_, key) => {
    const user = userEvent.setup()
    render(<Harness />)

    const input = screen.getByLabelText('Project tags')
    await user.click(input)
    await user.paste('  MyTag  ')
    await user.keyboard(key)

    expect(screen.getByText('MyTag')).toBeInTheDocument()
    expect(input).toHaveValue('')
  })

  it('commits trimmed pending text on blur and clears the input', async () => {
    const user = userEvent.setup()
    render(<Harness />)

    const input = screen.getByLabelText('Project tags')
    await user.click(input)
    await user.paste('  BlurTag  ')
    await user.click(screen.getByRole('button', { name: 'Outside' }))

    expect(screen.getByText('BlurTag')).toBeInTheDocument()
    expect(input).toHaveValue('')
  })

  it('commits a clicked suggestion with canonical casing without a blur race', async () => {
    const user = userEvent.setup()
    render(<Harness existingTags={['CanonicalTag']} />)

    const input = screen.getByLabelText('Project tags')
    await user.type(input, 'can')
    await user.click(screen.getByRole('option', { name: 'CanonicalTag' }))

    expect(screen.getByText('CanonicalTag')).toBeInTheDocument()
    expect(screen.queryByText('can')).not.toBeInTheDocument()
    expect(input).toHaveValue('')
  })

  it('selects a canonical suggestion with keyboard navigation', async () => {
    const user = userEvent.setup()
    render(<Harness existingTags={['CanonicalTag', 'Candy']} />)

    const input = screen.getByLabelText('Project tags')
    await user.type(input, 'can')
    await user.keyboard('{ArrowDown}')

    expect(screen.getByRole('option', { name: 'CanonicalTag' })).toHaveClass(
      'bg-purple-100',
    )

    await user.keyboard('{Enter}')

    expect(screen.getByText('CanonicalTag')).toBeInTheDocument()
    expect(input).toHaveValue('')
  })

  it('suppresses case-insensitive duplicates and still clears pending text', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    render(
      <TagInput
        value={['FDM']}
        onChange={onChange}
        existingTags={['FDM']}
        label="Project tags"
      />,
    )

    const input = screen.getByLabelText('Project tags')
    await user.type(input, 'fdm{Enter}')

    expect(onChange).not.toHaveBeenCalled()
    expect(input).toHaveValue('')
    expect(screen.getAllByText('FDM')).toHaveLength(1)
  })

  it('removes pills with an accessible remove button', async () => {
    const user = userEvent.setup()
    render(<Harness initialValue={['FDM', 'CustomTag']} />)

    await user.click(screen.getByRole('button', { name: 'Remove tag FDM' }))

    expect(screen.queryByText('FDM')).not.toBeInTheDocument()
    expect(screen.getByText('CustomTag')).toBeInTheDocument()
  })

  it('colors catalog tags purple and new tags green case-insensitively', () => {
    render(<Harness initialValue={['fdm', 'CustomTag']} existingTags={['FDM']} />)

    const existingPill = screen.getByText('fdm').closest('li')
    const newPill = screen.getByText('CustomTag').closest('li')

    expect(existingPill).toHaveClass(
      'bg-purple-100',
      'border-purple-400',
      'text-purple-700',
    )
    expect(newPill).toHaveClass('bg-green-100', 'border-green-400', 'text-green-700')
  })
})
