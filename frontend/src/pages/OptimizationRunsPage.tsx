import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { useProjectStore } from '@/store/projectStore'
import { optimizationRunsApi } from '@/api/optimizationRuns'
import { StatusBadge } from '@/components/shared/StatusBadge'

interface NewRunForm {
  languages: string
  content_types: string
  max_iterations: number
  auto_pr: boolean
}

const defaultForm: NewRunForm = {
  languages: '',
  content_types: '',
  max_iterations: 5,
  auto_pr: false,
}

export function OptimizationRunsPage() {
  const projectId = useProjectStore((s) => s.currentProjectId)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState<NewRunForm>(defaultForm)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['optimization-runs', projectId],
    queryFn: () => optimizationRunsApi.list(projectId!),
    enabled: !!projectId,
  })

  const createMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      optimizationRunsApi.create(projectId!, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimization-runs', projectId] })
      setShowForm(false)
      setForm(defaultForm)
    },
  })

  if (!projectId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-gray-500">
        Select a project to view optimization runs.
      </div>
    )
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const languages = form.languages
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    const contentTypes = form.content_types
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)

    createMutation.mutate({
      filters: {
        languages: languages.length > 0 ? languages : null,
        content_types: contentTypes.length > 0 ? contentTypes : null,
      },
      max_iterations: form.max_iterations,
      auto_pr: form.auto_pr,
    })
  }

  const runs = data?.runs ?? []

  const inputClass =
    'rounded-md border border-gray-300 px-3 py-1.5 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500'

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold text-gray-900">Optimization Runs</h2>
        <button
          onClick={() => setShowForm(!showForm)}
          className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2"
        >
          {showForm ? 'Cancel' : 'New Optimization Run'}
        </button>
      </div>

      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="rounded-lg border border-gray-200 bg-white p-4 space-y-4"
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">
                Languages (comma-separated)
              </label>
              <input
                type="text"
                placeholder="e.g. es, fr, de"
                value={form.languages}
                onChange={(e) => setForm({ ...form, languages: e.target.value })}
                className={inputClass}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">
                Content Types (comma-separated)
              </label>
              <input
                type="text"
                placeholder="e.g. text, vtt"
                value={form.content_types}
                onChange={(e) => setForm({ ...form, content_types: e.target.value })}
                className={inputClass}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Max Iterations</label>
              <input
                type="number"
                min={1}
                max={20}
                value={form.max_iterations}
                onChange={(e) =>
                  setForm({ ...form, max_iterations: parseInt(e.target.value, 10) || 5 })
                }
                className={`${inputClass} w-24`}
              />
            </div>
            <div className="flex items-end gap-2 pb-1">
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input
                  type="checkbox"
                  checked={form.auto_pr}
                  onChange={(e) => setForm({ ...form, auto_pr: e.target.checked })}
                  className="h-4 w-4 rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                />
                Auto-create PR on completion
              </label>
            </div>
          </div>

          {createMutation.isError && (
            <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {createMutation.error instanceof Error
                ? createMutation.error.message
                : 'Failed to create run'}
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50"
            >
              {createMutation.isPending ? 'Creating...' : 'Start Run'}
            </button>
          </div>
        </form>
      )}

      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
        </div>
      )}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load optimization runs:{' '}
          {error instanceof Error ? error.message : 'Unknown error'}
        </div>
      )}

      {!isLoading && !isError && runs.length === 0 && (
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">
          No optimization runs yet. Start one to improve translation quality.
        </div>
      )}

      {!isLoading && !isError && runs.length > 0 && (
        <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Run ID
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Status
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Trigger
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Created
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Iterations
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Outcome
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  PR
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {runs.map((run) => (
                <tr
                  key={run.run_id}
                  onClick={() => navigate(`/optimization/${run.run_id}`)}
                  className="cursor-pointer transition-colors hover:bg-gray-50"
                >
                  <td className="whitespace-nowrap px-4 py-3 text-sm font-mono text-gray-700">
                    {run.run_id.slice(0, 8)}...
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <StatusBadge status={run.status} />
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                    {run.trigger}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                    {new Date(run.created_at).toLocaleString()}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                    {run.iterations?.length ?? 0} / {run.max_iterations}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                    {run.iterations && run.iterations.length > 0
                      ? run.iterations[run.iterations.length - 1].outcome ?? '-'
                      : '-'}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm">
                    {run.pr_url ? (
                      <a
                        href={run.pr_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="text-indigo-600 hover:text-indigo-800 underline"
                      >
                        View PR
                      </a>
                    ) : (
                      <span className="text-gray-400">-</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
