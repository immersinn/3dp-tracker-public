import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ToastContainer from '../components/Toast'
import { ToastProvider } from '../context/ToastContext'
import Projects from './Projects'
import type { Node } from '../api/client'

// ---------------------------------------------------------------------------
// Mocks
// ---------------------------------------------------------------------------

const mockGetProjects = vi.fn()
const mockGetEdges = vi.fn()
const mockGetProjectStatuses = vi.fn()
const mockGetTags = vi.fn()
const mockCreateNode = vi.fn()

vi.mock('../api/client', () => ({
  getProjects: (...args: unknown[]) => mockGetProjects(...args),
  getEdges: (...args: unknown[]) => mockGetEdges(...args),
  getProjectStatuses: (...args: unknown[]) => mockGetProjectStatuses(...args),
  getTags: (...args: unknown[]) => mockGetTags(...args),
  createNode: (...args: unknown[]) => mockCreateNode(...args),
}))

// ---------------------------------------------------------------------------
// Fixtures
// ---------------------------------------------------------------------------

const base: Node = {
  id: 'proj-0001-0000-0000-000000000000',
  type: 'Project',
  label: 'Test Project',
  meta: {},
  tags: [],
  path: null,
  path_hash: null,
  created_at: '2026-01-01T00:00:00',
  updated_at: '2026-01-01T00:00:00',
}

function renderProjects() {
  return render(
    <MemoryRouter>
      <ToastProvider>
        <Projects />
        <ToastContainer />
      </ToastProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  mockGetEdges.mockResolvedValue([])
  mockGetProjectStatuses.mockResolvedValue([])
  mockGetTags.mockResolvedValue([])
  mockCreateNode.mockResolvedValue(base)
})

describe('Projects — tag creation', () => {
  it('loads suggestions and submits existing and new tags as an array', async () => {
    mockGetProjects.mockResolvedValue([])
    mockGetTags.mockResolvedValue(['fdm', 'petg'])

    renderProjects()
    await userEvent.click(screen.getByRole('button', { name: /new project/i }))

    await userEvent.type(
      screen.getByRole('textbox', { name: /name/i }),
      'Tagged Project',
    )
    const tagInput = screen.getByRole('combobox', { name: /tags/i })
    await userEvent.type(tagInput, 'fd')
    await userEvent.click(await screen.findByRole('option', { name: 'fdm' }))
    await userEvent.type(tagInput, 'Flexible{Enter}')
    await userEvent.click(screen.getByRole('button', { name: /^create$/i }))

    await waitFor(() =>
      expect(mockCreateNode).toHaveBeenCalledWith(
        expect.objectContaining({
          type: 'Project',
          label: 'Tagged Project',
          tags: ['fdm', 'Flexible'],
        }),
      ),
    )
    expect(mockGetTags).toHaveBeenCalledOnce()
  })
})

// ---------------------------------------------------------------------------
// Status color mapping — spec scenarios 1 & 2
// ---------------------------------------------------------------------------

describe('Projects — status card colors', () => {
  it('applies red color class to a blocked project card', async () => {
    mockGetProjects.mockResolvedValue([{ ...base, meta: { status: 'blocked' } }])
    renderProjects()
    await waitFor(() =>
      expect(document.querySelector('.bg-red-100')).toBeInTheDocument(),
    )
  })

  it('applies green color class to a complete project card', async () => {
    mockGetProjects.mockResolvedValue([{ ...base, meta: { status: 'complete' } }])
    renderProjects()
    await waitFor(() =>
      expect(document.querySelector('.bg-green-100')).toBeInTheDocument(),
    )
  })

  it('applies yellow color class to a paused project card', async () => {
    mockGetProjects.mockResolvedValue([{ ...base, meta: { status: 'paused' } }])
    renderProjects()
    await waitFor(() =>
      expect(document.querySelector('.bg-yellow-100')).toBeInTheDocument(),
    )
  })

  it('uses type-based indigo color when status is absent', async () => {
    mockGetProjects.mockResolvedValue([{ ...base, meta: {} }])
    renderProjects()
    await waitFor(() => screen.getByText('Test Project'))
    // indigo is the Project type default; no red/green/yellow override
    expect(document.querySelector('.bg-red-100')).not.toBeInTheDocument()
    expect(document.querySelector('.bg-green-100')).not.toBeInTheDocument()
    expect(document.querySelector('.bg-indigo-100')).toBeInTheDocument()
  })

  it('renders the project label on the card', async () => {
    mockGetProjects.mockResolvedValue([{ ...base, label: 'Hydro Tower' }])
    renderProjects()
    await waitFor(() => expect(screen.getByText('Hydro Tower')).toBeInTheDocument())
  })
})
