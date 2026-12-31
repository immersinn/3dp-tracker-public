import { render, screen, act, fireEvent } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'

import ToastContainer from './Toast'
import { ToastProvider, useToastContext } from '../context/ToastContext'

// Helper component that exposes showToast to tests via a button.
function ToastTrigger({ message, level }: { message: string; level?: 'error' | 'warn' | 'info' }) {
  const { showToast } = useToastContext()
  return (
    <button onClick={() => showToast(message, level)}>
      trigger
    </button>
  )
}

function renderToast(message = 'Test notification', level?: 'error' | 'warn' | 'info') {
  return render(
    <ToastProvider>
      <ToastTrigger message={message} level={level} />
      <ToastContainer />
    </ToastProvider>,
  )
}

describe('ToastContainer — render', () => {
  it('renders nothing when there are no toasts', () => {
    render(
      <ToastProvider>
        <ToastContainer />
      </ToastProvider>,
    )
    expect(screen.queryByRole('button', { name: 'Dismiss' })).not.toBeInTheDocument()
  })

  it('shows the toast message after showToast is called', async () => {
    renderToast('Something went wrong', 'error')
    await userEvent.click(screen.getByRole('button', { name: 'trigger' }))
    expect(screen.getByText('Something went wrong')).toBeInTheDocument()
  })

  it('shows the Dismiss button for each active toast', async () => {
    renderToast()
    await userEvent.click(screen.getByRole('button', { name: 'trigger' }))
    expect(screen.getByRole('button', { name: 'Dismiss' })).toBeInTheDocument()
  })

  it('renders multiple toasts when showToast is called multiple times', async () => {
    render(
      <ToastProvider>
        <ToastTrigger message="First" />
        <ToastTrigger message="Second" />
        <ToastContainer />
      </ToastProvider>,
    )
    const triggers = screen.getAllByRole('button', { name: 'trigger' })
    await userEvent.click(triggers[0])
    await userEvent.click(triggers[1])
    expect(screen.getByText('First')).toBeInTheDocument()
    expect(screen.getByText('Second')).toBeInTheDocument()
  })
})

describe('ToastContainer — dismiss', () => {
  it('removes the toast when Dismiss is clicked', async () => {
    renderToast('Dismiss me')
    await userEvent.click(screen.getByRole('button', { name: 'trigger' }))
    await userEvent.click(screen.getByRole('button', { name: 'Dismiss' }))
    expect(screen.queryByText('Dismiss me')).not.toBeInTheDocument()
  })
})

describe('ToastContainer — auto-dismiss', () => {
  // fireEvent (synchronous) is used instead of userEvent here because userEvent
  // uses internal pointer/hover timers that deadlock when vi.useFakeTimers() is active.
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('removes the toast automatically after 4000ms', () => {
    renderToast('Auto-dismiss me')
    fireEvent.click(screen.getByRole('button', { name: 'trigger' }))

    expect(screen.getByText('Auto-dismiss me')).toBeInTheDocument()

    act(() => {
      vi.advanceTimersByTime(4000)
    })

    expect(screen.queryByText('Auto-dismiss me')).not.toBeInTheDocument()
  })

  it('is still visible before the 4000ms timeout elapses', () => {
    renderToast('Still here')
    fireEvent.click(screen.getByRole('button', { name: 'trigger' }))

    act(() => {
      vi.advanceTimersByTime(3999)
    })

    expect(screen.getByText('Still here')).toBeInTheDocument()
  })
})

describe('ToastContainer — severity levels', () => {
  it.each([
    ['error', 'bg-red-600'],
    ['warn', 'bg-yellow-500'],
    ['info', 'bg-indigo-600'],
  ] as const)('applies correct style class for level=%s', async (level, expectedClass) => {
    renderToast('Level test', level)
    await userEvent.click(screen.getByRole('button', { name: 'trigger' }))
    const toast = screen.getByText('Level test').closest('div')
    expect(toast?.className).toContain(expectedClass)
  })
})
