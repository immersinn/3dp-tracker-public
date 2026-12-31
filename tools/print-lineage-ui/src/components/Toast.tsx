import { useToastContext } from '../context/ToastContext'

const LEVEL_STYLES = {
  error: 'bg-red-600 text-white',
  warn: 'bg-yellow-500 text-white',
  info: 'bg-indigo-600 text-white',
}

export default function ToastContainer() {
  const { toasts, dismissToast } = useToastContext()

  if (toasts.length === 0) return null

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={`flex items-start justify-between gap-3 rounded-lg px-4 py-3 shadow-lg text-sm ${LEVEL_STYLES[t.level]}`}
        >
          <span>{t.message}</span>
          <button
            onClick={() => dismissToast(t.id)}
            className="shrink-0 opacity-70 hover:opacity-100 leading-none text-base"
            aria-label="Dismiss"
          >
            ×
          </button>
        </div>
      ))}
    </div>
  )
}
