import { useId, useState } from 'react'
import type { KeyboardEvent } from 'react'

export interface TagInputProps {
  value: string[]
  onChange: (tags: string[]) => void
  existingTags: string[]
  label?: string
}

const EXISTING_TAG_CLASSES = 'bg-purple-100 border-purple-400 text-purple-700'
const NEW_TAG_CLASSES = 'bg-green-100 border-green-400 text-green-700'

export default function TagInput({
  value,
  onChange,
  existingTags,
  label = 'Tags',
}: TagInputProps) {
  const [pending, setPending] = useState('')
  const [activeSuggestionIndex, setActiveSuggestionIndex] = useState(-1)
  const inputId = useId()
  const suggestionsId = `${inputId}-suggestions`
  const normalizedValues = new Set(value.map((tag) => tag.toLocaleLowerCase()))
  const prefix = pending.trim().toLocaleLowerCase()
  const seenSuggestions = new Set<string>()
  const suggestions =
    prefix.length === 0
      ? []
      : existingTags.filter((tag) => {
          const normalizedTag = tag.toLocaleLowerCase()
          if (
            seenSuggestions.has(normalizedTag) ||
            normalizedValues.has(normalizedTag) ||
            !normalizedTag.startsWith(prefix)
          ) {
            return false
          }
          seenSuggestions.add(normalizedTag)
          return true
        })

  function commitTag(tag: string) {
    const trimmedTag = tag.trim()
    setPending('')
    setActiveSuggestionIndex(-1)

    if (
      trimmedTag.length === 0 ||
      normalizedValues.has(trimmedTag.toLocaleLowerCase())
    ) {
      return
    }

    onChange([...value, trimmedTag])
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown' && suggestions.length > 0) {
      event.preventDefault()
      setActiveSuggestionIndex((current) =>
        current < suggestions.length - 1 ? current + 1 : 0,
      )
      return
    }

    if (event.key === 'ArrowUp' && suggestions.length > 0) {
      event.preventDefault()
      setActiveSuggestionIndex((current) =>
        current > 0 ? current - 1 : suggestions.length - 1,
      )
      return
    }

    if (event.key !== ' ' && event.key !== 'Enter' && event.key !== 'Tab') {
      return
    }

    if (event.key !== 'Tab') {
      event.preventDefault()
    }
    const selectedSuggestion =
      event.key === 'Enter' && activeSuggestionIndex >= 0
        ? suggestions[activeSuggestionIndex]
        : undefined
    commitTag(selectedSuggestion ?? pending)
  }

  function removeTag(index: number) {
    onChange(value.filter((_, tagIndex) => tagIndex !== index))
  }

  return (
    <div>
      <label htmlFor={inputId} className="block text-xs text-gray-600 mb-0.5">
        {label}
      </label>

      {value.length > 0 && (
        <ul className="flex flex-wrap gap-1 mb-1" aria-label={`${label} selected`}>
          {value.map((tag, index) => {
            const isExisting = existingTags.some(
              (existingTag) =>
                existingTag.toLocaleLowerCase() === tag.toLocaleLowerCase(),
            )

            return (
              <li
                key={`${tag.toLocaleLowerCase()}-${index}`}
                className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-sm ${
                  isExisting ? EXISTING_TAG_CLASSES : NEW_TAG_CLASSES
                }`}
              >
                <span>{tag}</span>
                <button
                  type="button"
                  onClick={() => removeTag(index)}
                  className="font-semibold leading-none"
                  aria-label={`Remove tag ${tag}`}
                >
                  ×
                </button>
              </li>
            )
          })}
        </ul>
      )}

      <div className="relative">
        <input
          id={inputId}
          type="text"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={suggestions.length > 0}
          aria-controls={suggestionsId}
          aria-activedescendant={
            activeSuggestionIndex >= 0
              ? `${suggestionsId}-${activeSuggestionIndex}`
              : undefined
          }
          value={pending}
          onChange={(event) => {
            setPending(event.target.value)
            setActiveSuggestionIndex(-1)
          }}
          onKeyDown={handleKeyDown}
          onBlur={() => commitTag(pending)}
          className="w-full rounded border border-gray-300 px-2 py-1 text-sm"
        />

        {suggestions.length > 0 && (
          <ul
            id={suggestionsId}
            role="listbox"
            className="absolute z-10 mt-1 w-full rounded border border-gray-300 bg-white shadow"
          >
            {suggestions.map((tag, index) => (
              <li key={tag}>
                <button
                  id={`${suggestionsId}-${index}`}
                  type="button"
                  role="option"
                  aria-selected={index === activeSuggestionIndex}
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={() => commitTag(tag)}
                  onMouseEnter={() => setActiveSuggestionIndex(index)}
                  className={`block w-full px-2 py-1 text-left text-sm ${
                    index === activeSuggestionIndex
                      ? 'bg-purple-100'
                      : 'hover:bg-gray-100'
                  }`}
                >
                  {tag}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
