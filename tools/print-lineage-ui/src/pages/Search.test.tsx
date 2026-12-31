import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { type ReactElement } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ToastContainer from '../components/Toast'
import { ToastProvider } from '../context/ToastContext'
import Search from './Search'

// ---------------------------------------------------------------------------
// Mocks
// ---------------------------------------------------------------------------

const mockSearch = vi.fn()
const mockAgentChat = vi.fn()

vi.mock('../api/client', () => ({
  search: (...args: unknown[]) => mockSearch(...args),
  agentChat: (...args: unknown[]) => mockAgentChat(...args),
}))

function renderSearch(ui: ReactElement = <Search />) {
  return render(
    <MemoryRouter>
      <ToastProvider>
        {ui}
        <ToastContainer />
      </ToastProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  mockSearch.mockResolvedValue([])
  mockAgentChat.mockResolvedValue({ reply: 'Here you go.', sources: [] })
})

// ---------------------------------------------------------------------------
// 7.7a — both sections present without any click
// ---------------------------------------------------------------------------

describe('Search — layout', () => {
  it('renders the keyword search input without any click', () => {
    renderSearch()
    expect(screen.getByPlaceholderText(/search labels and tags/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^search$/i })).toBeInTheDocument()
  })

  it('renders the AI chat input without any click', () => {
    renderSearch()
    expect(screen.getByPlaceholderText(/ask about your prints/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^ask$/i })).toBeInTheDocument()
  })

  it('renders section headings for both search modes', () => {
    renderSearch()
    expect(screen.getByText('Keyword')).toBeInTheDocument()
    expect(screen.getByText('Ask AI')).toBeInTheDocument()
  })
})

// ---------------------------------------------------------------------------
// 7.7b — keyword search works
// ---------------------------------------------------------------------------

describe('Search — keyword search', () => {
  it('renders the search input and Search submit button', () => {
    renderSearch()
    expect(screen.getByPlaceholderText(/search labels and tags/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^search$/i })).toBeInTheDocument()
  })
})

// ---------------------------------------------------------------------------
// 7.7c — AI chat input present
// ---------------------------------------------------------------------------

describe('Search — AI chat', () => {
  it('renders the chat input and Ask submit button', () => {
    renderSearch()
    expect(screen.getByPlaceholderText(/ask about your prints/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^ask$/i })).toBeInTheDocument()
  })

  it('sends prior assistant sources and evidence with a follow-up', async () => {
    const source = { id: 'board-1', type: 'PlannedBoard', label: 'Board 1' }
    const evidence = {
      kind: 'instance_edge',
      label: 'Board belongs to project',
      ontology_iri:
        'https://schemas.3dp-tracker.dev/ontology/printing-process#requiresBoard',
      edge_id: 'edge-1',
      from_node_id: 'part-1',
      to_node_id: 'board-1',
      edge_type: 'REQUIRES_BOARD',
    }
    mockAgentChat
      .mockResolvedValueOnce({
        reply: 'Board 1 is complete.',
        sources: [source],
        evidence: [evidence],
      })
      .mockResolvedValueOnce({ reply: 'It used Print 1.', sources: [] })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'Which board is complete?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))
    await screen.findByText('Board 1 is complete.')

    await userEvent.type(input, 'Which Print completed it?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))
    await screen.findByText('It used Print 1.')

    expect(mockAgentChat).toHaveBeenNthCalledWith(2, 'Which Print completed it?', [
      { role: 'user', content: 'Which board is complete?' },
      {
        role: 'assistant',
        content: 'Board 1 is complete.',
        sources: [source],
        evidence: [evidence],
      },
    ])
  })
})

// ---------------------------------------------------------------------------
// 7.7d — loading state
// ---------------------------------------------------------------------------

describe('Search — AI loading state', () => {
  it('disables the submit button and shows Thinking… while loading', async () => {
    mockAgentChat.mockReturnValue(new Promise(() => {}))

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'what projects?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    await waitFor(() => {
      expect(screen.getByText('Thinking…')).toBeInTheDocument()
    })
    expect(screen.getByRole('button', { name: '…' })).toBeDisabled()
  })
})

// ---------------------------------------------------------------------------
// 7.7e — 503 error message
// ---------------------------------------------------------------------------

describe('Search — AI error handling', () => {
  it('shows "not available" message on 503 response', async () => {
    mockAgentChat.mockRejectedValue(new Error('POST /agent/chat → 503'))

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'hello?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    await waitFor(() => {
      expect(screen.getByText(/agent not available/i)).toBeInTheDocument()
    })
  })
})

// ---------------------------------------------------------------------------
// Collapsible sources
// ---------------------------------------------------------------------------

describe('Search — collapsible sources', () => {
  it('shows toggle button but hides source pills by default', async () => {
    mockAgentChat.mockResolvedValue({
      reply: 'Here are your results.',
      sources: [
        { id: 'abc1', type: 'Project', label: 'Tower v1' },
        { id: 'abc2', type: 'Print', label: 'Print #1' },
      ],
    })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'show me projects')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: /show 2 sources/i }),
      ).toBeInTheDocument()
    })
    expect(screen.queryByText('Tower v1')).not.toBeInTheDocument()
    expect(screen.queryByText('Print #1')).not.toBeInTheDocument()
  })

  it('reveals source pills after clicking the toggle', async () => {
    mockAgentChat.mockResolvedValue({
      reply: 'Here are your results.',
      sources: [
        { id: 'abc1', type: 'Project', label: 'Tower v1' },
        { id: 'abc2', type: 'Print', label: 'Print #1' },
      ],
    })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'show me projects')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: /show 2 sources/i }),
      ).toBeInTheDocument()
    })

    await userEvent.click(screen.getByRole('button', { name: /show 2 sources/i }))

    expect(screen.getByText('Tower v1')).toBeInTheDocument()
    expect(screen.getByText('Print #1')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /hide sources/i })).toBeInTheDocument()
  })

  it('collapses sources again after clicking Hide sources', async () => {
    mockAgentChat.mockResolvedValue({
      reply: 'Done.',
      sources: [{ id: 'abc1', type: 'Project', label: 'Tower v1' }],
    })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'any projects?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /show 1 source/i })).toBeInTheDocument()
    })

    await userEvent.click(screen.getByRole('button', { name: /show 1 source/i }))
    expect(screen.getByText('Tower v1')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /hide sources/i }))
    expect(screen.queryByText('Tower v1')).not.toBeInTheDocument()
  })

  it('renders nothing for a reply with no sources', async () => {
    mockAgentChat.mockResolvedValue({ reply: 'No sources here.', sources: [] })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'anything?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    await waitFor(() => {
      expect(screen.getByText('No sources here.')).toBeInTheDocument()
    })
    expect(screen.queryByRole('button', { name: /show/i })).not.toBeInTheDocument()
  })
})

// ---------------------------------------------------------------------------
// Reply-scoped semantic evidence
// ---------------------------------------------------------------------------

describe('Search — semantic evidence', () => {
  it('hides evidence by default, then reveals its label, kind, and edge details', async () => {
    mockAgentChat.mockResolvedValue({
      reply: 'The print uses this spool.',
      sources: [],
      evidence: [
        {
          kind: 'instance_edge',
          label: 'Print uses spool',
          ontology_iri:
            'https://schemas.3dp-tracker.dev/ontology/printing-process#usesSpool',
          edge_id: 'edge-1',
          from_node_id: 'print-1',
          to_node_id: 'spool-1',
          edge_type: 'USED_SPOOL',
        },
      ],
    })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'which spool?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    const showEvidence = await screen.findByRole('button', {
      name: /show 1 semantic evidence item/i,
    })
    expect(showEvidence).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByText('Print uses spool')).not.toBeInTheDocument()

    await userEvent.click(showEvidence)

    expect(showEvidence).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByText('Print uses spool')).toBeInTheDocument()
    expect(screen.getByText(/kind: instance edge/i)).toBeInTheDocument()
    expect(screen.getByText(/edge: edge-1/i)).toBeInTheDocument()
    expect(screen.getByText(/type: used_spool/i)).toBeInTheDocument()
  })

  it('collapses only the evidence associated with the selected reply', async () => {
    mockAgentChat
      .mockResolvedValueOnce({
        reply: 'First reply.',
        sources: [],
        evidence: [
          {
            kind: 'ontology',
            label: 'First evidence',
            ontology_iri:
              'https://schemas.3dp-tracker.dev/ontology/printing-process#Project',
          },
        ],
      })
      .mockResolvedValueOnce({
        reply: 'Second reply.',
        sources: [],
        evidence: [
          {
            kind: 'capability_limit',
            label: 'Second evidence',
            ontology_iri:
              'https://schemas.3dp-tracker.dev/ontology/printing-process#Assembly',
          },
        ],
      })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'first question')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))
    await screen.findByText('First reply.')

    await userEvent.type(input, 'second question')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))
    await screen.findByText('Second reply.')

    const showEvidence = screen.getAllByRole('button', {
      name: /show 1 semantic evidence item/i,
    })
    await userEvent.click(showEvidence[0])
    expect(screen.getByText('First evidence')).toBeInTheDocument()
    expect(screen.queryByText('Second evidence')).not.toBeInTheDocument()

    await userEvent.click(
      screen.getByRole('button', { name: /hide semantic evidence/i }),
    )
    expect(screen.queryByText('First evidence')).not.toBeInTheDocument()
    expect(screen.queryByText('Second evidence')).not.toBeInTheDocument()
  })

  it('renders evidence without sources', async () => {
    mockAgentChat.mockResolvedValue({
      reply: 'The ontology defines projects.',
      sources: [],
      evidence: [
        {
          kind: 'ontology',
          label: 'Project',
          ontology_iri:
            'https://schemas.3dp-tracker.dev/ontology/printing-process#Project',
        },
      ],
    })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'what is a project?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    expect(
      await screen.findByRole('button', { name: /show 1 semantic evidence item/i }),
    ).toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: /show .*source/i }),
    ).not.toBeInTheDocument()
  })

  it('leaves replies without evidence unchanged when the response omits evidence', async () => {
    mockAgentChat.mockResolvedValue({ reply: 'No evidence here.', sources: [] })

    renderSearch()
    const input = screen.getByPlaceholderText(/ask about your prints/i)
    await userEvent.type(input, 'anything else?')
    await userEvent.click(screen.getByRole('button', { name: /^ask$/i }))

    await screen.findByText('No evidence here.')
    expect(
      screen.queryByRole('button', { name: /semantic evidence/i }),
    ).not.toBeInTheDocument()
  })
})
