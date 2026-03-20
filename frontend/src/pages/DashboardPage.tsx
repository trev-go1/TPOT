import { useState } from 'react'
import { useProjectStore } from '@/store/projectStore'
import { DimensionCards } from '@/components/dashboard/DimensionCards'
import { LanguageHeatmap } from '@/components/dashboard/LanguageHeatmap'
import { IssueTable } from '@/components/dashboard/IssueTable'
import { RunsTable } from '@/components/dashboard/RunsTable'
import type { Issue } from '@/types'

// Placeholder issues until a dedicated issues API endpoint is wired up
const placeholderIssues: Issue[] = []

export function DashboardPage() {
  const projectId = useProjectStore((s) => s.currentProjectId)
  const [since, setSince] = useState('')
  const [until, setUntil] = useState('')

  if (!projectId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-gray-500">
        Select a project to get started.
      </div>
    )
  }

  return (
    <div className="space-y-8">
      {/* Filter bar */}
      <div className="flex flex-wrap items-center gap-4">
        <h2 className="text-xl font-semibold text-gray-900">Dashboard</h2>
        <div className="ml-auto flex items-center gap-3">
          <label className="flex items-center gap-1.5 text-xs text-gray-600">
            From
            <input
              type="date"
              value={since}
              onChange={(e) => setSince(e.target.value)}
              className="rounded border border-gray-300 px-2 py-1 text-xs text-gray-700 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
          </label>
          <label className="flex items-center gap-1.5 text-xs text-gray-600">
            To
            <input
              type="date"
              value={until}
              onChange={(e) => setUntil(e.target.value)}
              className="rounded border border-gray-300 px-2 py-1 text-xs text-gray-700 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
          </label>
          {(since || until) && (
            <button
              type="button"
              className="text-xs text-indigo-600 hover:text-indigo-800"
              onClick={() => {
                setSince('')
                setUntil('')
              }}
            >
              Clear
            </button>
          )}
        </div>
      </div>

      {/* Section 1: Quality Overview */}
      <section>
        <h3 className="mb-3 text-lg font-semibold text-gray-800">
          Quality Overview
        </h3>
        <DimensionCards
          projectId={projectId}
          since={since || undefined}
          until={until || undefined}
        />
      </section>

      {/* Section 2: Language Quality Matrix */}
      <section>
        <h3 className="mb-3 text-lg font-semibold text-gray-800">
          Language Quality Matrix
        </h3>
        <LanguageHeatmap
          projectId={projectId}
          since={since || undefined}
          until={until || undefined}
        />
      </section>

      {/* Section 3: Active Issues */}
      <section>
        <h3 className="mb-3 text-lg font-semibold text-gray-800">
          Active Issues
        </h3>
        <IssueTable issues={placeholderIssues} />
      </section>

      {/* Section 4: Recent Optimization Runs */}
      <section>
        <h3 className="mb-3 text-lg font-semibold text-gray-800">
          Recent Optimization Runs
        </h3>
        <RunsTable projectId={projectId} />
      </section>
    </div>
  )
}
