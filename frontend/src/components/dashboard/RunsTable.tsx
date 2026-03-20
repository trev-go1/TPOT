import { useNavigate } from 'react-router-dom'
import { useOptimizationRuns } from '@/hooks/useMetrics'
import { StatusBadge } from '@/components/shared/StatusBadge'

interface RunsTableProps {
  projectId: string
}

function truncateId(id: string): string {
  return id.length > 8 ? id.slice(0, 8) + '...' : id
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function RunsTable({ projectId }: RunsTableProps) {
  const navigate = useNavigate()
  const { data, isLoading } = useOptimizationRuns(projectId)

  if (isLoading) {
    return (
      <div className="animate-pulse rounded-lg border border-gray-200 bg-white p-6">
        <div className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-8 rounded bg-gray-100" />
          ))}
        </div>
      </div>
    )
  }

  const runs = (data?.runs ?? []).slice(0, 5)

  if (runs.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white px-6 py-12 text-center text-sm text-gray-500">
        No optimization runs yet.
      </div>
    )
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="border-b border-gray-200 bg-gray-50">
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Run ID
            </th>
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Status
            </th>
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Trigger
            </th>
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Created
            </th>
            <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">
              Iterations
            </th>
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              PR
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {runs.map((run) => (
            <tr
              key={run.run_id}
              className="cursor-pointer hover:bg-gray-50"
              onClick={() => navigate(`/optimization/${run.run_id}`)}
            >
              <td className="whitespace-nowrap px-3 py-2 font-mono text-xs text-gray-700">
                {truncateId(run.run_id)}
              </td>
              <td className="whitespace-nowrap px-3 py-2">
                <StatusBadge status={run.status} />
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-xs capitalize text-gray-600">
                {run.trigger}
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-xs text-gray-600">
                {formatDate(run.created_at)}
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-right text-xs text-gray-700">
                {run.iterations?.length ?? 0}
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-xs">
                {run.pr_url ? (
                  <a
                    href={run.pr_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-indigo-600 hover:text-indigo-800 hover:underline"
                    onClick={(e) => e.stopPropagation()}
                  >
                    View PR
                  </a>
                ) : (
                  <span className="text-gray-300">--</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
