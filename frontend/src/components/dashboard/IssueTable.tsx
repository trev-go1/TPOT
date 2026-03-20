import type { Issue } from '@/types'

interface IssueTableProps {
  issues: Issue[]
}

function severityClasses(severity: string): string {
  switch (severity) {
    case 'high':
      return 'bg-red-100 text-red-800'
    case 'medium':
      return 'bg-yellow-100 text-yellow-800'
    case 'low':
      return 'bg-blue-100 text-blue-800'
    default:
      return 'bg-gray-100 text-gray-700'
  }
}

function truncate(text: string, max: number): string {
  if (text.length <= max) return text
  return text.slice(0, max) + '...'
}

export function IssueTable({ issues }: IssueTableProps) {
  if (issues.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white px-6 py-12 text-center text-sm text-gray-500">
        No issues detected.
      </div>
    )
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="border-b border-gray-200 bg-gray-50">
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Severity
            </th>
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Dimension
            </th>
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Languages
            </th>
            <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">
              Frequency
            </th>
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Description
            </th>
            <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">
              Action
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {issues.map((issue) => (
            <tr key={issue.issue_id} className="hover:bg-gray-50">
              <td className="whitespace-nowrap px-3 py-2">
                <span
                  className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium capitalize ${severityClasses(issue.severity)}`}
                >
                  {issue.severity}
                </span>
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-xs text-gray-700">
                {issue.dimension.replace(/_/g, ' ')}
              </td>
              <td className="px-3 py-2 font-mono text-xs text-gray-600">
                {issue.affected_languages.join(', ')}
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-right text-xs text-gray-700">
                {(issue.frequency * 100).toFixed(1)}%
              </td>
              <td className="max-w-xs px-3 py-2 text-xs text-gray-600">
                {truncate(issue.description, 100)}
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-right">
                <button
                  type="button"
                  className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-indigo-700"
                  onClick={() => {
                    // Placeholder for optimization trigger
                  }}
                >
                  Start Optimization
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
