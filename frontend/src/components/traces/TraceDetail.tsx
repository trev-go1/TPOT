import type { TraceExploreItem } from '@/types'
import { ScoreBadge } from '@/components/shared/ScoreBadge'

interface TraceDetailProps {
  trace: TraceExploreItem
}

export function TraceDetail({ trace }: TraceDetailProps) {
  const judgeResult = trace.judge_result

  return (
    <div className="space-y-4 rounded-lg border border-gray-200 bg-white p-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gray-900">Trace Detail</h3>
        <div className="flex items-center gap-2 text-xs text-gray-500">
          <span>ID: {trace.trace_id.slice(0, 8)}...</span>
          {trace.model_id && <span>Model: {trace.model_id}</span>}
        </div>
      </div>

      {/* Source and translation side by side */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <h4 className="mb-1 text-xs font-medium text-gray-500">
            Source ({trace.source_language})
          </h4>
          <div className="max-h-48 overflow-y-auto rounded border border-gray-100 bg-gray-50 p-3 text-sm text-gray-800">
            {trace.source_text}
          </div>
        </div>
        <div>
          <h4 className="mb-1 text-xs font-medium text-gray-500">
            Translation ({trace.target_language})
          </h4>
          <div className="max-h-48 overflow-y-auto rounded border border-gray-100 bg-gray-50 p-3 text-sm text-gray-800">
            {trace.translated_text}
          </div>
        </div>
      </div>

      {/* Judge scores */}
      {judgeResult && (
        <div>
          <h4 className="mb-2 text-xs font-medium text-gray-500">Judge Scores</h4>
          <div className="flex items-center gap-2 mb-3">
            <span className="text-xs text-gray-500">Overall:</span>
            <ScoreBadge score={judgeResult.overall_numeric_score} />
            <span className={`text-xs ${judgeResult.pass_ ? 'text-green-600' : 'text-red-600'}`}>
              {judgeResult.pass_ ? 'PASS' : 'FAIL'}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
            {Object.entries(judgeResult.scores).map(([dim, ds]) => (
              <div
                key={dim}
                className="rounded border border-gray-100 bg-gray-50 p-2"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-gray-700">{ds.label}</span>
                  <ScoreBadge score={ds.score} />
                </div>
                <p className="mt-1 text-xs text-gray-500 line-clamp-2">{ds.why}</p>
              </div>
            ))}
          </div>
          {judgeResult.failing_dimensions.length > 0 && (
            <div className="mt-2">
              <span className="text-xs text-red-600">
                Failing: {judgeResult.failing_dimensions.join(', ')}
              </span>
            </div>
          )}
        </div>
      )}

      {/* Metadata */}
      <div className="flex flex-wrap gap-x-6 gap-y-1 text-xs text-gray-500">
        {trace.input_token_count != null && (
          <span>Input tokens: {trace.input_token_count.toLocaleString()}</span>
        )}
        {trace.output_token_count != null && (
          <span>Output tokens: {trace.output_token_count.toLocaleString()}</span>
        )}
        {trace.latency_ms != null && <span>Latency: {trace.latency_ms}ms</span>}
        {trace.cost_usd != null && <span>Cost: ${trace.cost_usd.toFixed(4)}</span>}
        {trace.system_prompt_version && (
          <span>System prompt: {trace.system_prompt_version}</span>
        )}
      </div>
    </div>
  )
}
