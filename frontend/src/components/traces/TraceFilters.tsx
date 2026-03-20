import { useState } from 'react'
import type { TraceExploreParams } from '@/api/traces'

interface TraceFiltersProps {
  onApply: (filters: TraceExploreParams) => void
}

export function TraceFilters({ onApply }: TraceFiltersProps) {
  const [language, setLanguage] = useState('')
  const [contentType, setContentType] = useState('')
  const [since, setSince] = useState('')
  const [until, setUntil] = useState('')
  const [minScore, setMinScore] = useState('')
  const [maxScore, setMaxScore] = useState('')
  const [search, setSearch] = useState('')

  function handleApply() {
    const filters: TraceExploreParams = {}
    if (language) filters.language = language
    if (contentType) filters.content_type = contentType
    if (since) filters.since = since
    if (until) filters.until = until
    if (minScore) filters.min_score = parseFloat(minScore)
    if (maxScore) filters.max_score = parseFloat(maxScore)
    if (search) filters.search = search
    onApply(filters)
  }

  function handleReset() {
    setLanguage('')
    setContentType('')
    setSince('')
    setUntil('')
    setMinScore('')
    setMaxScore('')
    setSearch('')
    onApply({})
  }

  const inputClass =
    'rounded-md border border-gray-300 px-3 py-1.5 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500'

  return (
    <div className="flex flex-wrap items-end gap-3 rounded-lg border border-gray-200 bg-white p-4">
      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-gray-500">Language</label>
        <input
          type="text"
          placeholder="e.g. es"
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          className={`${inputClass} w-24`}
        />
      </div>

      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-gray-500">Content Type</label>
        <select
          value={contentType}
          onChange={(e) => setContentType(e.target.value)}
          className={`${inputClass} w-32`}
        >
          <option value="">All</option>
          <option value="text">text</option>
          <option value="vtt">vtt</option>
          <option value="json_ui">json_ui</option>
          <option value="po">po</option>
          <option value="xliff">xliff</option>
        </select>
      </div>

      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-gray-500">Since</label>
        <input
          type="date"
          value={since}
          onChange={(e) => setSince(e.target.value)}
          className={`${inputClass} w-36`}
        />
      </div>

      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-gray-500">Until</label>
        <input
          type="date"
          value={until}
          onChange={(e) => setUntil(e.target.value)}
          className={`${inputClass} w-36`}
        />
      </div>

      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-gray-500">Min Score</label>
        <input
          type="number"
          step="0.1"
          min="1"
          max="5"
          placeholder="1.0"
          value={minScore}
          onChange={(e) => setMinScore(e.target.value)}
          className={`${inputClass} w-20`}
        />
      </div>

      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-gray-500">Max Score</label>
        <input
          type="number"
          step="0.1"
          min="1"
          max="5"
          placeholder="5.0"
          value={maxScore}
          onChange={(e) => setMaxScore(e.target.value)}
          className={`${inputClass} w-20`}
        />
      </div>

      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-gray-500">Search</label>
        <input
          type="text"
          placeholder="Search text..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className={`${inputClass} w-40`}
        />
      </div>

      <div className="flex gap-2">
        <button
          onClick={handleApply}
          className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2"
        >
          Apply
        </button>
        <button
          onClick={handleReset}
          className="rounded-md border border-gray-300 bg-white px-4 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2"
        >
          Reset
        </button>
      </div>
    </div>
  )
}
