import { createContext, useContext, useState, useCallback, type ReactNode } from 'react'

export type ToastLevel = 'error' | 'warn' | 'info'

export interface ToastItem {
  id: number
  message: string
  level: ToastLevel
}

interface ToastContextValue {
  toasts: ToastItem[]
  showToast: (message: string, level?: ToastLevel) => void
  dismissToast: (id: number) => void
}

const ToastContext = createContext<ToastContextValue | null>(null)

let _nextId = 0

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([])

  const dismissToast = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const showToast = useCallback(
    (message: string, level: ToastLevel = 'info') => {
      const id = ++_nextId
      setToasts((prev) => [...prev, { id, message, level }])
      setTimeout(() => dismissToast(id), 4000)
    },
    [dismissToast],
  )

  return (
    <ToastContext.Provider value={{ toasts, showToast, dismissToast }}>
      {children}
    </ToastContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export function useToastContext(): ToastContextValue {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToastContext must be used within ToastProvider')
  return ctx
}
