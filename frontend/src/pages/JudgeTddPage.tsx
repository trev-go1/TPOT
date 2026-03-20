import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { useProjectStore } from '@/store/projectStore'
import { judgeTddApi } from '@/api/judgeTdd'
import { tracesApi } from '@/api/traces'
import { StatusBadge } from '@/components/shared/StatusBadge'
import type { JudgeTDDRun, TraceExploreItem, CodedFailureTrace, CodedPassingTrace } from '@/types'

type WizardStep = 1 | 2 | 3 | 4 | 5

const BUG_CATEGORIES = [
  { value: 'language_specific_rules', label: 'Language-Specific Rules' },
  { value: 'dimension_gap', label: 'Dimension Gap' },
  { value: 'scoring_criteria', label: 'Scoring Criteria' },
  { value: 'new_dimension', label: 'New Dimension' },
]

interface TraceTag {
  trace_id: string
  tag: 'failure' | 'passing' | null
  expected_dimension: string
  expected_score: number
  description: string
}

export function JudgeTddPage() {
  const projectId = useProjectStore((s) => s.currentProjectId)
  const [step, setStep] = useState<WizardStep>(1)
  const [activeTddId, setActiveTddId] = useState<string | null>(null)

  // Step 1: Bug definition
  const [bugDescription, setBugDescription] = useState('')
  const [bugCategory, setBugCategory] = useState(BUG_CATEGORIES[0].value)

  // Step 2: Trace coding
  const [traceTags, setTraceTags] = useState<TraceTag[]>([])

  // Fetch traces for coding step
  const { data: tracesData, isLoading: tracesLoading } = useQuery({
    queryKey: ['traces-explore', projectId, { limit: 50 }],
    queryFn: () => tracesApi.explore(projectId!, { limit: 50 }),
    enabled: !!projectId && step === 2,
  })

  // Fetch active TDD run with polling
  const { data: tddRun } = useQuery({
    queryKey: ['judge-tdd', projectId, activeTddId],
    queryFn: () => judgeTddApi.get(projectId!, activeTddId!),
    enabled: !!projectId && !!activeTddId,
    refetchInterval: (query) => {
      const d = query.state.data as JudgeTDDRun | undefined
      if (!d) return false
      return d.status !== 'complete' && d.status !== 'failed' ? 5000 : false
    },
  })

  const createMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      judgeTddApi.create(projectId!, payload),
    onSuccess: (data) => {
      setActiveTddId(data.tdd_run_id)
      setStep(3)
    },
  })

  if (!projectId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-gray-500">
        Select a project to view Judge TDD runs.
      </div>
    )
  }

  // Derive step from tddRun status when available
  function getEffectiveStep(): WizardStep {
    if (!tddRun) return step
    switch (tddRun.status) {
      case 'coding_traces':
        return 2
      case 'iterating_judge':
        return 3
      case 'validating':
        return 4
      case 'complete':
      case 'failed':
        return 5
      default:
        return step
    }
  }

  function handleStartCoding() {
    if (!bugDescription.trim()) return
    // Initialize trace tags when moving to step 2
    setStep(2)
  }

  function handleSubmitRun() {
    const failures: CodedFailureTrace[] = traceTags
      .filter((t) => t.tag === 'failure')
      .map((t) => ({
        trace_id: t.trace_id,
        expected_dimension: t.expected_dimension,
        expected_max_score: t.expected_score,
        failure_description: t.description,
      }))

    const passing: CodedPassingTrace[] = traceTags
      .filter((t) => t.tag === 'passing')
      .map((t) => ({
        trace_id: t.trace_id,
        expected_min_score: t.expected_score,
        description: t.description,
      }))

    createMutation.mutate({
      bug_description: bugDescription,
      bug_category: bugCategory,
      coded_failure_traces: failures,
      coded_passing_traces: passing,
    })
  }

  function updateTraceTag(traceId: string, updates: Partial<TraceTag>) {
    setTraceTags((prev) => {
      const existing = prev.find((t) => t.trace_id === traceId)
      if (existing) {
        return prev.map((t) => (t.trace_id === traceId ? { ...t, ...updates } : t))
      }
      return [
        ...prev,
        {
          trace_id: traceId,
          tag: null,
          expected_dimension: '',
          expected_score: 3,
          description: '',
          ...updates,
        },
      ]
    })
  }

  const effectiveStep = activeTddId ? getEffectiveStep() : step
  const isTerminal = tddRun?.status === 'complete' || tddRun?.status === 'failed'
  const iterations = (tddRun?.iterations ?? []) as Array<Record<string, unknown>>

  const inputClass =
    'rounded-md border border-gray-300 px-3 py-1.5 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500'

  const stepLabels = [
    'Bug Definition',
    'Trace Coding',
    'Run Progress',
    'Validation',
    'Result',
  ]

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold text-gray-900">Judge TDD</h2>

      {/* Step indicators */}
      <nav className="flex items-center gap-2">
        {stepLabels.map((label, idx) => {
          const stepNum = (idx + 1) as WizardStep
          const isActive = effectiveStep === stepNum
          const isPast = effectiveStep > stepNum
          return (
            <div key={stepNum} className="flex items-center gap-2">
              {idx > 0 && <div className="h-px w-6 bg-gray-300" />}
              <div className="flex items-center gap-1.5">
                <div
                  className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-medium ${
                    isActive
                      ? 'bg-indigo-600 text-white'
                      : isPast
                        ? 'bg-indigo-100 text-indigo-700'
                        : 'bg-gray-100 text-gray-500'
                  }`}
                >
                  {stepNum}
                </div>
                <span
                  className={`text-xs font-medium ${
                    isActive ? 'text-indigo-600' : isPast ? 'text-indigo-500' : 'text-gray-400'
                  }`}
                >
                  {label}
                </span>
              </div>
            </div>
          )
        })}
      </nav>

      {/* Step 1: Bug Definition */}
      {effectiveStep === 1 && (
        <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-4">
          <h3 className="text-sm font-semibold text-gray-900">Define the Bug</h3>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-gray-500">Description</label>
            <textarea
              rows={4}
              value={bugDescription}
              onChange={(e) => setBugDescription(e.target.value)}
              placeholder="Describe the judge behavior that needs fixing. Be specific about what the judge is getting wrong."
              className={`${inputClass} w-full resize-y`}
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-gray-500">Category</label>
            <select
              value={bugCategory}
              onChange={(e) => setBugCategory(e.target.value)}
              className={`${inputClass} w-64`}
            >
              {BUG_CATEGORIES.map((cat) => (
                <option key={cat.value} value={cat.value}>
                  {cat.label}
                </option>
              ))}
            </select>
          </div>
          <div className="flex justify-end">
            <button
              onClick={handleStartCoding}
              disabled={!bugDescription.trim()}
              className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50"
            >
              Next: Code Traces
            </button>
          </div>
        </div>
      )}

      {/* Step 2: Trace Coding */}
      {effectiveStep === 2 && !activeTddId && (
        <div className="space-y-4">
          <div className="rounded-lg border border-gray-200 bg-white p-4">
            <h3 className="text-sm font-semibold text-gray-900">Code Traces</h3>
            <p className="mt-1 text-xs text-gray-500">
              Tag traces as failure or passing examples. Failure traces should demonstrate the bug,
              passing traces should be correctly scored by the judge.
            </p>
          </div>

          {tracesLoading && (
            <div className="flex items-center justify-center py-8">
              <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
            </div>
          )}

          {tracesData && tracesData.traces.length > 0 && (
            <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-3 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Trace
                    </th>
                    <th className="px-3 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Score
                    </th>
                    <th className="px-3 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Tag
                    </th>
                    <th className="px-3 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Expected Dim
                    </th>
                    <th className="px-3 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Expected Score
                    </th>
                    <th className="px-3 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Description
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {tracesData.traces.slice(0, 20).map((trace: TraceExploreItem) => {
                    const tag = traceTags.find((t) => t.trace_id === trace.trace_id)
                    return (
                      <tr key={trace.trace_id} className="hover:bg-gray-50">
                        <td className="whitespace-nowrap px-3 py-2 text-xs font-mono text-gray-600">
                          {trace.trace_id.slice(0, 8)}...
                          <br />
                          <span className="text-gray-400">
                            {trace.source_language} &rarr; {trace.target_language}
                          </span>
                        </td>
                        <td className="whitespace-nowrap px-3 py-2 text-sm text-gray-700">
                          {trace.judge_result?.overall_numeric_score?.toFixed(1) ?? '-'}
                        </td>
                        <td className="whitespace-nowrap px-3 py-2">
                          <select
                            value={tag?.tag ?? ''}
                            onChange={(e) =>
                              updateTraceTag(trace.trace_id, {
                                tag: (e.target.value || null) as 'failure' | 'passing' | null,
                              })
                            }
                            className="rounded border border-gray-300 px-2 py-1 text-xs"
                          >
                            <option value="">-</option>
                            <option value="failure">Failure</option>
                            <option value="passing">Passing</option>
                          </select>
                        </td>
                        <td className="px-3 py-2">
                          {tag?.tag === 'failure' && (
                            <input
                              type="text"
                              value={tag?.expected_dimension ?? ''}
                              onChange={(e) =>
                                updateTraceTag(trace.trace_id, {
                                  expected_dimension: e.target.value,
                                })
                              }
                              placeholder="dimension"
                              className="w-24 rounded border border-gray-300 px-2 py-1 text-xs"
                            />
                          )}
                        </td>
                        <td className="px-3 py-2">
                          {tag?.tag && (
                            <input
                              type="number"
                              step={0.5}
                              min={1}
                              max={5}
                              value={tag?.expected_score ?? 3}
                              onChange={(e) =>
                                updateTraceTag(trace.trace_id, {
                                  expected_score: parseFloat(e.target.value) || 3,
                                })
                              }
                              className="w-16 rounded border border-gray-300 px-2 py-1 text-xs"
                            />
                          )}
                        </td>
                        <td className="px-3 py-2">
                          {tag?.tag && (
                            <input
                              type="text"
                              value={tag?.description ?? ''}
                              onChange={(e) =>
                                updateTraceTag(trace.trace_id, {
                                  description: e.target.value,
                                })
                              }
                              placeholder="Why this trace?"
                              className="w-40 rounded border border-gray-300 px-2 py-1 text-xs"
                            />
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}

          {tracesData && tracesData.traces.length === 0 && (
            <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">
              No traces available to code. Ingest some traces first.
            </div>
          )}

          <div className="flex items-center justify-between">
            <button
              onClick={() => setStep(1)}
              className="rounded-md border border-gray-300 bg-white px-4 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2"
            >
              Back
            </button>
            <div className="flex items-center gap-3">
              <span className="text-xs text-gray-500">
                {traceTags.filter((t) => t.tag === 'failure').length} failures,{' '}
                {traceTags.filter((t) => t.tag === 'passing').length} passing
              </span>
              <button
                onClick={handleSubmitRun}
                disabled={
                  createMutation.isPending ||
                  traceTags.filter((t) => t.tag !== null).length === 0
                }
                className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50"
              >
                {createMutation.isPending ? 'Starting...' : 'Start TDD Run'}
              </button>
            </div>
          </div>

          {createMutation.isError && (
            <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {createMutation.error instanceof Error
                ? createMutation.error.message
                : 'Failed to create TDD run'}
            </div>
          )}
        </div>
      )}

      {/* Step 3: Run Progress */}
      {effectiveStep === 3 && tddRun && (
        <div className="space-y-4">
          <div className="flex items-center gap-3 rounded-lg border border-blue-200 bg-blue-50 px-4 py-3">
            <div className="h-4 w-4 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
            <span className="text-sm text-blue-700">
              Iterating on judge prompt... Refreshing every 5 seconds.
            </span>
          </div>

          <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-3">
            <div className="flex items-center gap-3">
              <h3 className="text-sm font-semibold text-gray-900">TDD Run</h3>
              <StatusBadge status={tddRun.status} />
            </div>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm sm:grid-cols-4">
              <div>
                <dt className="font-medium text-gray-500">Bug Category</dt>
                <dd className="capitalize text-gray-700">
                  {tddRun.bug_category.replace(/_/g, ' ')}
                </dd>
              </div>
              <div>
                <dt className="font-medium text-gray-500">Max Iterations</dt>
                <dd className="text-gray-700">{tddRun.max_iterations}</dd>
              </div>
              <div>
                <dt className="font-medium text-gray-500">Failure Traces</dt>
                <dd className="text-gray-700">{tddRun.coded_failure_traces.length}</dd>
              </div>
              <div>
                <dt className="font-medium text-gray-500">Passing Traces</dt>
                <dd className="text-gray-700">{tddRun.coded_passing_traces.length}</dd>
              </div>
            </dl>
          </div>

          {iterations.length > 0 && (
            <div className="space-y-2">
              <h4 className="text-sm font-medium text-gray-700">Iterations</h4>
              {iterations.map((iter, idx) => (
                <div
                  key={idx}
                  className="rounded-lg border border-gray-200 bg-white px-4 py-3 text-sm"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-gray-900">Iteration {idx + 1}</span>
                    <div className="flex items-center gap-3 text-xs text-gray-500">
                      {iter.detection_rate != null && (
                        <span>
                          Detection:{' '}
                          <span className="font-medium text-gray-700">
                            {((iter.detection_rate as number) * 100).toFixed(1)}%
                          </span>
                        </span>
                      )}
                      {iter.false_positive_rate != null && (
                        <span>
                          False Positive:{' '}
                          <span className="font-medium text-gray-700">
                            {((iter.false_positive_rate as number) * 100).toFixed(1)}%
                          </span>
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Step 4: Validation */}
      {effectiveStep === 4 && tddRun && (
        <div className="space-y-4">
          <div className="flex items-center gap-3 rounded-lg border border-indigo-200 bg-indigo-50 px-4 py-3">
            <div className="h-4 w-4 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
            <span className="text-sm text-indigo-700">
              Validating against broader corpus...
            </span>
          </div>

          <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-900">Validation in Progress</h3>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm sm:grid-cols-3">
              {tddRun.final_detection_rate != null && (
                <div>
                  <dt className="font-medium text-gray-500">Detection Rate</dt>
                  <dd className="text-gray-700">
                    {(tddRun.final_detection_rate * 100).toFixed(1)}%
                  </dd>
                </div>
              )}
              {tddRun.final_false_positive_rate != null && (
                <div>
                  <dt className="font-medium text-gray-500">False Positive Rate</dt>
                  <dd className="text-gray-700">
                    {(tddRun.final_false_positive_rate * 100).toFixed(1)}%
                  </dd>
                </div>
              )}
              {tddRun.final_judge_version && (
                <div>
                  <dt className="font-medium text-gray-500">Judge Version</dt>
                  <dd className="font-mono text-gray-700">{tddRun.final_judge_version}</dd>
                </div>
              )}
            </dl>
          </div>
        </div>
      )}

      {/* Step 5: Result */}
      {effectiveStep === 5 && tddRun && (
        <div className="space-y-4">
          {tddRun.status === 'failed' && tddRun.error_message && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-4">
              <h3 className="text-sm font-medium text-red-800">TDD Run Failed</h3>
              <p className="mt-1 text-sm text-red-700">{tddRun.error_message}</p>
            </div>
          )}

          {tddRun.status === 'complete' && (
            <div className="rounded-lg border border-green-200 bg-green-50 p-4 space-y-3">
              <h3 className="text-sm font-semibold text-green-900">TDD Run Complete</h3>
              <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm sm:grid-cols-4">
                <div>
                  <dt className="font-medium text-green-700">Detection Rate</dt>
                  <dd className="text-green-900">
                    {tddRun.final_detection_rate != null
                      ? `${(tddRun.final_detection_rate * 100).toFixed(1)}%`
                      : '-'}
                  </dd>
                </div>
                <div>
                  <dt className="font-medium text-green-700">False Positive Rate</dt>
                  <dd className="text-green-900">
                    {tddRun.final_false_positive_rate != null
                      ? `${(tddRun.final_false_positive_rate * 100).toFixed(1)}%`
                      : '-'}
                  </dd>
                </div>
                <div>
                  <dt className="font-medium text-green-700">Judge Version</dt>
                  <dd className="font-mono text-green-900">
                    {tddRun.final_judge_version ?? '-'}
                  </dd>
                </div>
                <div>
                  <dt className="font-medium text-green-700">Iterations Used</dt>
                  <dd className="text-green-900">{iterations.length}</dd>
                </div>
              </dl>
            </div>
          )}

          {tddRun.pr_url && (
            <div className="rounded-lg border border-gray-200 bg-white p-4">
              <span className="text-sm text-gray-700">Pull Request: </span>
              <a
                href={tddRun.pr_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-indigo-600 hover:text-indigo-800 underline"
              >
                {tddRun.pr_url}
              </a>
            </div>
          )}

          <div className="flex items-center gap-3">
            <button
              onClick={() => {
                setActiveTddId(null)
                setStep(1)
                setBugDescription('')
                setBugCategory(BUG_CATEGORIES[0].value)
                setTraceTags([])
              }}
              className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2"
            >
              Start New TDD Run
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
