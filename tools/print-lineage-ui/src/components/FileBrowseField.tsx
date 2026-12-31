import type { ChangeEvent, RefObject } from 'react'
import type { Node } from '../api/client'
import type { BrowseState } from '../hooks/useFileBrowseRegister'

interface FileBrowseFieldProps {
  id: string
  label: string
  accept: string
  options: Node[]
  value: string
  onChange: (id: string) => void
  browseState: BrowseState
  fileInputRef: RefObject<HTMLInputElement>
  onBrowse: (e: ChangeEvent<HTMLInputElement>) => void
  onRegister: (filename: string) => void
  registerLabel: string
  placeholder?: string
  required?: boolean
  disabled?: boolean
  disabledHint?: string
}

/**
 * Select-with-browse-and-register field: pick an existing node from the
 * dropdown, or browse a local file, match it against existing nodes by
 * filename, and register it inline if it isn't in the graph yet. Shared by
 * the GCode field on Print Log, the board field on the project build plan,
 * and the 3mf master-reference field on build parts.
 */
export default function FileBrowseField({
  id,
  label,
  accept,
  options,
  value,
  onChange,
  browseState,
  fileInputRef,
  onBrowse,
  onRegister,
  registerLabel,
  placeholder,
  required,
  disabled,
  disabledHint,
}: FileBrowseFieldProps) {
  return (
    <div>
      <label htmlFor={id} className="block text-xs text-gray-600 mb-0.5">
        {label}
      </label>
      <div className="flex gap-2 items-center">
        <select
          id={id}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="flex-1 border rounded px-2 py-1 text-sm disabled:bg-gray-100 disabled:text-gray-500"
          required={required}
          disabled={disabled}
        >
          <option value="">{placeholder ?? '— none —'}</option>
          {options.map((node) => (
            <option key={node.id} value={node.id}>
              {node.label}
            </option>
          ))}
        </select>
        {!disabled && (
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="px-2 py-1 border rounded text-sm text-gray-600 hover:bg-gray-50 whitespace-nowrap"
          >
            Browse…
          </button>
        )}
        <input
          ref={fileInputRef}
          type="file"
          accept={accept}
          className="hidden"
          onChange={onBrowse}
        />
      </div>
      {disabled && disabledHint && (
        <p className="text-xs text-gray-500 mt-1">{disabledHint}</p>
      )}
      {!disabled && browseState.status === 'matched' && (
        <p className="text-xs text-green-600 mt-1">✓ {browseState.filename} matched</p>
      )}
      {!disabled && browseState.status === 'unmatched' && (
        <div className="flex items-center gap-2 mt-1">
          <p className="text-xs text-gray-500">&quot;{browseState.filename}&quot; not in graph.</p>
          <button
            type="button"
            onClick={() => onRegister(browseState.filename)}
            className="text-xs text-indigo-600 underline"
          >
            {registerLabel}
          </button>
        </div>
      )}
      {!disabled && browseState.status === 'registering' && (
        <p className="text-xs text-gray-400 mt-1">Registering…</p>
      )}
    </div>
  )
}
