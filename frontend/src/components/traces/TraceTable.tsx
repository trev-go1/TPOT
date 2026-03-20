import type { TraceExploreItem } from '@/types'
import { ScoreBadge } from '@/components/shared/ScoreBadge'

interface TraceTableProps {
  traces: TraceExploreItem[]
  selectedTraceId: string | null
  onSelectTrace: (traceId: string) => void
}

export function TraceTable({ traces, selectedTraceId, onSelectTrace }: TraceTableProps) {
  if (traces.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">
        No traces found. Adjust your filters or ingest some traces.
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Timestamp
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Languages
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Content Type
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Score
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Annotations
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Source
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200">
          {traces.map((trace) => (
            <tr
              key={trace.trace_id}
              onClick={() => onSelectTrace(trace.trace_id)}
              className={`cursor-pointer transition-colors hover:bg-gray-50 ${
                selectedTraceId === trace.trace_id ? 'bg-indigo-50' : ''
              }`}
            >
              <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                {new Date(trace.timestamp).toLocaleString()}
              </td>
              <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                {trace.source_language} → {trace.target_language}
              </td>
              <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                {trace.content_type}
              </td>
              <td className="whitespace-nowrap px-4 py-3">
                <ScoreBadge score={trace.judge_result?.overall_numeric_score ?? null} />
              </td>
              <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                {trace.annotation_count > 0 ? (
                  <span className="inline-flex items-center rounded-full bg-indigo-100 px-2 py-0.5 text-xs font-medium text-indigo-700">
                    {trace.annotation_count}
                  </span>
                ) : (
                  <span className="text-gray-400">0</span>
                )}
              </td>
              <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                {trace.source}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
