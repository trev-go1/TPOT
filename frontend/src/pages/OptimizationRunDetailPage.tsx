import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useProjectStore } from '@/store/projectStore'
import { optimizationRunsApi } from '@/api/optimizationRuns'
import { StatusBadge } from '@/components/shared/StatusBadge'
import type { OptimizationRun, IterationResult } from '@/types'

function SeverityBadge({ severity }: { severity: string }) {
  const colors: Record<string, string> = {
    high: 'bg-red-100 text-red-800',
    medium: 'bg-yellow-100 text-yellow-800',
    low: 'bg-gray-100 text-gray-700',
  }
  return (
    <span
      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium capitalize ${colors[severity] ?? 'bg-gray-100 text-gray-700'}`}
    >
      {severity}
    </span>
  )
}

function IterationSection({ iteration, index }: { iteration: IterationResult; index: number }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="rounded-lg border border-gray-200 bg-white">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center justify-between px-4 py-3 text-left hover:bg-gray-50"
      >
        <div className="flex items-center gap-3">
          <span className="text-sm font-medium text-gray-900">
            Iteration {index + 1}
          </span>
          <StatusBadge status={iteration.status} />
          {iteration.outcome && (
            <span
              className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${
                iteration.outcome === 'improved'
                  ? 'bg-green-100 text-green-800'
                  : iteration.outcome === 'regressed'
                    ? 'bg-red-100 text-red-800'
                    : 'bg-yellow-100 text-yellow-800'
              }`}
            >
              {iteration.outcome}
            </span>
          )}
        </div>
        <svg
          className={`h-5 w-5 text-gray-400 transition-transform ${expanded ? 'rotate-180' : ''}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>
      {expanded && (
        <div className="border-t border-gray-200 px-4 py-3 space-y-2">
          <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
            <div>
              <dt className="font-medium text-gray-500">Issue Report ID</dt>
              <dd className="font-mono text-gray-700">
                {iteration.issue_report_id ? iteration.issue_report_id.slice(0, 12) + '...' : '-'}
              </dd>
            </div>
            <div>
              <dt className="font-medium text-gray-500">Draft ID</dt>
              <dd className="font-mono text-gray-700">
                {iteration.draft_id ? iteration.draft_id.slice(0, 12) + '...' : '-'}
              </dd>
            </div>
            <div>
              <dt className="font-medium text-gray-500">Comparison ID</dt>
              <dd className="font-mono text-gray-700">
                {iteration.comparison_id ? iteration.comparison_id.slice(0, 12) + '...' : '-'}
              </dd>
            </div>
            <div>
              <dt className="font-medium text-gray-500">Status</dt>
              <dd className="text-gray-700 capitalize">{iteration.status}</dd>
            </div>
          </dl>
        </div>
      )}
    </div>
  )
}

export function OptimizationRunDetailPage() {
  const { runId } = useParams<{ runId: string }>()
  const projectId = useProjectStore((s) => s.currentProjectId)
  const queryClient = useQueryClient()

  const { data: run, isLoading, isError, error } = useQuery({
    queryKey: ['optimization-run', projectId, runId],
    queryFn: () => optimizationRunsApi.get(projectId!, runId!),
    enabled: !!projectId && !!runId,
    refetchInterval: (query) => {
      const d = query.state.data as OptimizationRun | undefined
      if (!d) return false
      return d.status !== 'complete' && d.status !== 'failed' ? 5000 : false
    },
  })

  const approveMutation = useMutation({
    mutationFn: () => optimizationRunsApi.approve(projectId!, runId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimization-run', projectId, runId] })
    },
  })

  const rejectMutation = useMutation({
    mutationFn: () => optimizationRunsApi.reject(projectId!, runId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimization-run', projectId, runId] })
    },
  })

  if (!projectId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-gray-500">
        Select a project to view optimization runs.
      </div>
    )
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
      </div>
    )
  }

  if (isError) {
    return (
      <div className="space-y-4">
        <Link to="/optimization" className="text-sm text-indigo-600 hover:text-indigo-800">
          &larr; Back to runs
        </Link>
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load run: {error instanceof Error ? error.message : 'Unknown error'}
        </div>
      </div>
    )
  }

  if (!run) {
    return (
      <div className="space-y-4">
        <Link to="/optimization" className="text-sm text-indigo-600 hover:text-indigo-800">
          &larr; Back to runs
        </Link>
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">
          Run not found.
        </div>
      </div>
    )
  }

  const isTerminal = run.status === 'complete' || run.status === 'failed'
  const canApproveReject = run.status === 'complete' && !run.pr_url
  const iterations = run.iterations ?? []

  return (
    <div className="space-y-6">
      <Link to="/optimization" className="text-sm text-indigo-600 hover:text-indigo-800">
        &larr; Back to runs
      </Link>

      {/* Header */}
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-semibold text-gray-900">
              Optimization Run{' '}
              <span className="font-mono text-base text-gray-500">
                {run.run_id.slice(0, 12)}...
              </span>
            </h2>
            <p className="mt-1 text-sm text-gray-500">
              Triggered by <span className="font-medium text-gray-700">{run.triggered_by}</span>{' '}
              via {run.trigger}
            </p>
          </div>
          <StatusBadge status={run.status} />
        </div>
        <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-4">
          <div>
            <dt className="font-medium text-gray-500">Created</dt>
            <dd className="text-gray-700">{new Date(run.created_at).toLocaleString()}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Completed</dt>
            <dd className="text-gray-700">
              {run.completed_at ? new Date(run.completed_at).toLocaleString() : '-'}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Max Iterations</dt>
            <dd className="text-gray-700">{run.max_iterations}</dd>
          </div>
          <div>
            <dt className="font-medium text-gray-500">Significance Threshold</dt>
            <dd className="text-gray-700">{run.significance_threshold}</dd>
          </div>
        </dl>
        {run.filters && (
          <div className="mt-3 flex flex-wrap gap-2">
            {run.filters.languages?.map((l) => (
              <span
                key={l}
                className="inline-flex items-center rounded-full bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-700"
              >
                {l}
              </span>
            ))}
            {run.filters.content_types?.map((ct) => (
              <span
                key={ct}
                className="inline-flex items-center rounded-full bg-purple-50 px-2 py-0.5 text-xs font-medium text-purple-700"
              >
                {ct}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Error state */}
      {run.status === 'failed' && run.error_message && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4">
          <h3 className="text-sm font-medium text-red-800">Run Failed</h3>
          <p className="mt-1 text-sm text-red-700">{run.error_message}</p>
        </div>
      )}

      {/* Polling indicator */}
      {!isTerminal && (
        <div className="flex items-center gap-2 rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-700">
          <div className="h-4 w-4 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
          Run in progress. Refreshing every 5 seconds...
        </div>
      )}

      {/* Iterations */}
      <div className="space-y-3">
        <h3 className="text-lg font-semibold text-gray-900">
          Iterations ({iterations.length} / {run.max_iterations})
        </h3>
        {iterations.length === 0 ? (
          <div className="rounded-lg border border-gray-200 bg-white p-6 text-center text-sm text-gray-500">
            No iterations yet.
          </div>
        ) : (
          <div className="space-y-2">
            {iterations.map((iter, idx) => (
              <IterationSection key={iter.iteration} iteration={iter} index={idx} />
            ))}
          </div>
        )}
      </div>

      {/* Result / Actions */}
      {isTerminal && run.status === 'complete' && (
        <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-4">
          <h3 className="text-lg font-semibold text-gray-900">Result</h3>

          {run.pr_url ? (
            <div className="flex items-center gap-3">
              <span className="text-sm text-gray-700">Pull Request:</span>
              <a
                href={run.pr_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-indigo-600 hover:text-indigo-800 underline"
              >
                {run.pr_url}
              </a>
            </div>
          ) : canApproveReject ? (
            <div className="flex items-center gap-3">
              <button
                onClick={() => approveMutation.mutate()}
                disabled={approveMutation.isPending || rejectMutation.isPending}
                className="rounded-md bg-green-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 focus:ring-offset-2 disabled:opacity-50"
              >
                {approveMutation.isPending ? 'Approving...' : 'Approve & Create PR'}
              </button>
              <button
                onClick={() => rejectMutation.mutate()}
                disabled={approveMutation.isPending || rejectMutation.isPending}
                className="rounded-md border border-gray-300 bg-white px-4 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50"
              >
                {rejectMutation.isPending ? 'Rejecting...' : 'Reject'}
              </button>
              {(approveMutation.isError || rejectMutation.isError) && (
                <span className="text-sm text-red-600">
                  {approveMutation.error instanceof Error
                    ? approveMutation.error.message
                    : rejectMutation.error instanceof Error
                      ? rejectMutation.error.message
                      : 'Action failed'}
                </span>
              )}
            </div>
          ) : (
            <p className="text-sm text-gray-500">No PR created for this run.</p>
          )}
        </div>
      )}
    </div>
  )
}
