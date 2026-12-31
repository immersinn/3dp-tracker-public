import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import NodeCard from './NodeCard'
import type { Node } from '../api/client'

const baseNode: Node = {
  id: 'abcdef01-0000-0000-0000-000000000000',
  type: 'Project',
  label: 'Hydroponic Tower',
  meta: {},
  tags: [],
  path: null,
  path_hash: null,
  created_at: '2026-01-01T00:00:00.000000',
  updated_at: '2026-01-01T00:00:00.000000',
}

describe('NodeCard', () => {
  it('renders the node label', () => {
    render(<NodeCard node={baseNode} edges={[]} />)
    expect(screen.getByText('Hydroponic Tower')).toBeInTheDocument()
  })

  it('renders the node type', () => {
    render(<NodeCard node={baseNode} edges={[]} />)
    expect(screen.getByText('Project')).toBeInTheDocument()
  })

  it('renders the short node id', () => {
    render(<NodeCard node={baseNode} edges={[]} />)
    expect(screen.getByText('abcdef01')).toBeInTheDocument()
  })

  it('renders tags when present', () => {
    const node = { ...baseNode, tags: ['hydro', 'petg'] }
    render(<NodeCard node={node} edges={[]} />)
    expect(screen.getByText('hydro')).toBeInTheDocument()
    expect(screen.getByText('petg')).toBeInTheDocument()
  })

  it('renders meta key-value pairs', () => {
    const node = { ...baseNode, meta: { status: 'complete', printer: 'Bambu' } }
    render(<NodeCard node={node} edges={[]} />)
    expect(screen.getByText('status:')).toBeInTheDocument()
    expect(screen.getByText('complete')).toBeInTheDocument()
    expect(screen.getByText('Bambu')).toBeInTheDocument()
  })

  it('renders path when set', () => {
    const node = { ...baseNode, path: '/home/user/models/tower.FCStd' }
    render(<NodeCard node={node} edges={[]} />)
    expect(screen.getByText('/home/user/models/tower.FCStd')).toBeInTheDocument()
  })

  it('does not render a tags section when tags is empty', () => {
    render(<NodeCard node={baseNode} edges={[]} />)
    expect(screen.queryByRole('list')).not.toBeInTheDocument()
  })

  it('uses type-based color class when statusColor is absent', () => {
    const { container } = render(<NodeCard node={baseNode} edges={[]} />)
    const card = container.firstChild as HTMLElement
    expect(card.className).toContain('bg-indigo-100')
    expect(card.className).toContain('border-indigo-400')
  })

  it('uses statusColor override when provided', () => {
    const { container } = render(
      <NodeCard node={baseNode} edges={[]} statusColor="bg-red-100 border-red-400" />,
    )
    const card = container.firstChild as HTMLElement
    expect(card.className).toContain('bg-red-100')
    expect(card.className).toContain('border-red-400')
    expect(card.className).not.toContain('bg-indigo-100')
  })
})
