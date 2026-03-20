import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import {
  ScatterChart,
  Scatter,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Legend,
  Cell,
} from 'recharts'
import { useProjectStore } from '@/store/projectStore'
import { useProject } from '@/hooks/useProjects'
import { modelSweepsApi } from '@/api/modelSweeps'
import { StatusBadge } from '@/components/shared/StatusBadge'
import type { ModelSweep, ModelSweepResult } from '@/types'

interface NewSweepForm {
  model_ids: string
  sample_size: number
  quality_floor: number
  judge_model: string
}

const MODEL_COLORS = [
  '#6366f1', // indigo
  '#8b5cf6', // violet
  '#ec4899', // pink
  '#f59e0b', // amber
  '#10b981', // emerald
  '#06b6d4', // cyan
  '#f97316', // orange
  '#14b8a6', // teal
]

function parseModels(sweep: ModelSweep): ModelSweepResult[] {
  if (!sweep.models || !Array.isArray(sweep.models)) return []
  return sweep.models as unknown as ModelSweepResult[]
}

export function ModelSweepPage() {
  const projectId = useProjectStore((s) => s.currentProjectId)
  const { data: project } = useProject(projectId)
  const [activeSweepId, setActiveSweepId] = useState<string | null>(null)

  const defaultForm: NewSweepForm = {
    model_ids: '',
    sample_size: 100,
    quality_floor: project?.config?.quality_floor ?? 3.5,
    judge_model: project?.config?.judge_model_id ?? '',
  }

  const [form, setForm] = useState<NewSweepForm>(defaultForm)
  const [showForm, setShowForm] = useState(false)

  const createMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      modelSweepsApi.create(projectId!, payload),
    onSuccess: (data) => {
      setActiveSweepId(data.sweep_id)
      setShowForm(false)
    },
  })

  const { data: sweep, isLoading: sweepLoading } = useQuery({
    queryKey: ['model-sweep', projectId, activeSweepId],
    queryFn: () => modelSweepsApi.get(projectId!, activeSweepId!),
    enabled: !!projectId && !!activeSweepId,
    refetchInterval: (query) => {
      const d = query.state.data as ModelSweep | undefined
      if (!d) return false
      return d.status !== 'complete' && d.status !== 'failed' ? 5000 : false
    },
  })

  if (!projectId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-gray-500">
        Select a project to view model sweeps.
      </div>
    )
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const modelIds = form.model_ids
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    if (modelIds.length === 0) return

    createMutation.mutate({
      model_ids: modelIds,
      sample_size: form.sample_size,
      quality_floor: form.quality_floor,
      judge_model: form.judge_model || undefined,
    })
  }

  const models = sweep ? parseModels(sweep) : []
  const qualityFloor = form.quality_floor

  const inputClass =
    'rounded-md border border-gray-300 px-3 py-1.5 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500'

  const costQualityData = models.map((m, i) => ({
    model_id: m.model_id,
    cost: m.avg_cost_usd,
    score: m.mean_score,
    fill: MODEL_COLORS[i % MODEL_COLORS.length],
  }))

  const latencyData = models.map((m) => ({
    model_id: m.model_id,
    avg_latency: m.avg_latency_ms,
  }))

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold text-gray-900">Model Sweep</h2>
        <button
          onClick={() => setShowForm(!showForm)}
          className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2"
        >
          {showForm ? 'Cancel' : 'New Model Sweep'}
        </button>
      </div>

      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="rounded-lg border border-gray-200 bg-white p-4 space-y-4"
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1 sm:col-span-2">
              <label className="text-xs font-medium text-gray-500">
                Model IDs (comma-separated)
              </label>
              <input
                type="text"
                placeholder="e.g. gpt-4o, claude-3.5-sonnet, gemini-1.5-pro"
                value={form.model_ids}
                onChange={(e) => setForm({ ...form, model_ids: e.target.value })}
                className={inputClass}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Sample Size</label>
              <input
                type="number"
                min={10}
                max={1000}
                value={form.sample_size}
                onChange={(e) =>
                  setForm({ ...form, sample_size: parseInt(e.target.value, 10) || 100 })
                }
                className={`${inputClass} w-32`}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Quality Floor</label>
              <input
                type="number"
                step={0.1}
                min={1}
                max={5}
                value={form.quality_floor}
                onChange={(e) =>
                  setForm({ ...form, quality_floor: parseFloat(e.target.value) || 3.5 })
                }
                className={`${inputClass} w-32`}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Judge Model</label>
              <input
                type="text"
                placeholder="e.g. gpt-4o"
                value={form.judge_model}
                onChange={(e) => setForm({ ...form, judge_model: e.target.value })}
                className={inputClass}
              />
            </div>
          </div>

          {createMutation.isError && (
            <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {createMutation.error instanceof Error
                ? createMutation.error.message
                : 'Failed to create sweep'}
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50"
            >
              {createMutation.isPending ? 'Starting...' : 'Start Sweep'}
            </button>
          </div>
        </form>
      )}

      {/* Active sweep */}
      {activeSweepId && sweepLoading && (
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
        </div>
      )}

      {sweep && (
        <div className="space-y-6">
          {/* Sweep status header */}
          <div className="flex items-center justify-between rounded-lg border border-gray-200 bg-white px-4 py-3">
            <div className="flex items-center gap-3">
              <span className="text-sm font-medium text-gray-700">
                Sweep{' '}
                <span className="font-mono text-gray-500">
                  {sweep.sweep_id.slice(0, 12)}...
                </span>
              </span>
              <StatusBadge status={sweep.status} />
            </div>
            {sweep.status !== 'complete' && sweep.status !== 'failed' && (
              <div className="flex items-center gap-2 text-sm text-blue-600">
                <div className="h-3 w-3 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
                Running...
              </div>
            )}
          </div>

          {sweep.status === 'failed' && sweep.error_message && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              {sweep.error_message}
            </div>
          )}

          {models.length > 0 && (
            <>
              {/* Model comparison table */}
              <div className="rounded-lg border border-gray-200 bg-white">
                <div className="border-b border-gray-200 px-4 py-3">
                  <h3 className="text-sm font-semibold text-gray-900">Model Comparison</h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                          Metric
                        </th>
                        {models.map((m, i) => (
                          <th
                            key={m.model_id}
                            className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500"
                          >
                            <span
                              className="inline-flex items-center gap-1.5"
                            >
                              <span
                                className="inline-block h-2.5 w-2.5 rounded-full"
                                style={{ backgroundColor: MODEL_COLORS[i % MODEL_COLORS.length] }}
                              />
                              {m.model_id}
                            </span>
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-200">
                      <tr>
                        <td className="whitespace-nowrap px-4 py-3 text-sm font-medium text-gray-700">
                          Mean Score
                        </td>
                        {models.map((m) => {
                          const best = Math.max(...models.map((x) => x.mean_score))
                          return (
                            <td
                              key={m.model_id}
                              className={`whitespace-nowrap px-4 py-3 text-sm ${
                                m.mean_score === best
                                  ? 'font-semibold text-green-700'
                                  : m.mean_score < qualityFloor
                                    ? 'text-red-600'
                                    : 'text-gray-700'
                              }`}
                            >
                              {m.mean_score.toFixed(2)}
                            </td>
                          )
                        })}
                      </tr>
                      <tr>
                        <td className="whitespace-nowrap px-4 py-3 text-sm font-medium text-gray-700">
                          Pass Rate
                        </td>
                        {models.map((m) => {
                          const best = Math.max(...models.map((x) => x.pass_rate))
                          return (
                            <td
                              key={m.model_id}
                              className={`whitespace-nowrap px-4 py-3 text-sm ${
                                m.pass_rate === best
                                  ? 'font-semibold text-green-700'
                                  : 'text-gray-700'
                              }`}
                            >
                              {(m.pass_rate * 100).toFixed(1)}%
                            </td>
                          )
                        })}
                      </tr>
                      <tr>
                        <td className="whitespace-nowrap px-4 py-3 text-sm font-medium text-gray-700">
                          Cost / Trace
                        </td>
                        {models.map((m) => {
                          const best = Math.min(...models.map((x) => x.avg_cost_usd))
                          return (
                            <td
                              key={m.model_id}
                              className={`whitespace-nowrap px-4 py-3 text-sm ${
                                m.avg_cost_usd === best
                                  ? 'font-semibold text-green-700'
                                  : 'text-gray-700'
                              }`}
                            >
                              ${m.avg_cost_usd.toFixed(4)}
                            </td>
                          )
                        })}
                      </tr>
                      <tr>
                        <td className="whitespace-nowrap px-4 py-3 text-sm font-medium text-gray-700">
                          Avg Latency
                        </td>
                        {models.map((m) => {
                          const best = Math.min(...models.map((x) => x.avg_latency_ms))
                          return (
                            <td
                              key={m.model_id}
                              className={`whitespace-nowrap px-4 py-3 text-sm ${
                                m.avg_latency_ms === best
                                  ? 'font-semibold text-green-700'
                                  : 'text-gray-700'
                              }`}
                            >
                              {m.avg_latency_ms.toFixed(0)}ms
                            </td>
                          )
                        })}
                      </tr>
                      <tr>
                        <td className="whitespace-nowrap px-4 py-3 text-sm font-medium text-gray-700">
                          Trace Count
                        </td>
                        {models.map((m) => (
                          <td
                            key={m.model_id}
                            className="whitespace-nowrap px-4 py-3 text-sm text-gray-700"
                          >
                            {m.trace_count}
                          </td>
                        ))}
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Cost vs Quality Scatter */}
              <div className="rounded-lg border border-gray-200 bg-white p-4">
                <h3 className="mb-4 text-sm font-semibold text-gray-900">
                  Cost vs Quality
                </h3>
                <ResponsiveContainer width="100%" height={320}>
                  <ScatterChart margin={{ top: 10, right: 30, bottom: 20, left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis
                      dataKey="cost"
                      type="number"
                      name="Cost/trace"
                      unit="$"
                      tick={{ fontSize: 12 }}
                      label={{ value: 'Cost per trace ($)', position: 'bottom', offset: 5, style: { fontSize: 12 } }}
                    />
                    <YAxis
                      dataKey="score"
                      type="number"
                      name="Mean Score"
                      domain={[1, 5]}
                      tick={{ fontSize: 12 }}
                      label={{ value: 'Mean Score', angle: -90, position: 'insideLeft', style: { fontSize: 12 } }}
                    />
                    <Tooltip
                      content={({ payload }) => {
                        if (!payload || payload.length === 0) return null
                        const d = payload[0].payload as (typeof costQualityData)[0]
                        return (
                          <div className="rounded-md border border-gray-200 bg-white px-3 py-2 text-xs shadow-md">
                            <p className="font-medium">{d.model_id}</p>
                            <p>Score: {d.score.toFixed(2)}</p>
                            <p>Cost: ${d.cost.toFixed(4)}</p>
                          </div>
                        )
                      }}
                    />
                    <ReferenceLine
                      y={qualityFloor}
                      stroke="#ef4444"
                      strokeDasharray="5 5"
                      label={{ value: `Quality Floor (${qualityFloor})`, position: 'right', fill: '#ef4444', fontSize: 11 }}
                    />
                    <Scatter data={costQualityData} name="Models">
                      {costQualityData.map((entry, idx) => (
                        <Cell key={idx} fill={entry.fill} />
                      ))}
                    </Scatter>
                  </ScatterChart>
                </ResponsiveContainer>
              </div>

              {/* Latency Bar Chart */}
              <div className="rounded-lg border border-gray-200 bg-white p-4">
                <h3 className="mb-4 text-sm font-semibold text-gray-900">
                  Avg Latency by Model
                </h3>
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={latencyData} margin={{ top: 10, right: 30, bottom: 20, left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="model_id" tick={{ fontSize: 11 }} />
                    <YAxis
                      tick={{ fontSize: 12 }}
                      label={{ value: 'Latency (ms)', angle: -90, position: 'insideLeft', style: { fontSize: 12 } }}
                    />
                    <Tooltip
                      formatter={(value) => [`${Number(value).toFixed(0)}ms`, 'Avg Latency']}
                    />
                    <Bar dataKey="avg_latency" name="Avg Latency">
                      {latencyData.map((_entry, idx) => (
                        <Cell
                          key={idx}
                          fill={MODEL_COLORS[idx % MODEL_COLORS.length]}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Recommendation */}
              {sweep.recommendation && (
                <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-4">
                  <h3 className="text-sm font-semibold text-indigo-900">Recommendation</h3>
                  <div className="mt-2 space-y-1 text-sm text-indigo-800">
                    {String((sweep.recommendation as Record<string, unknown>).recommended_model ?? '') !== '' && (
                      <p>
                        <span className="font-medium">Recommended Model:</span>{' '}
                        {String((sweep.recommendation as Record<string, unknown>).recommended_model)}
                      </p>
                    )}
                    {String((sweep.recommendation as Record<string, unknown>).rationale ?? '') !== '' && (
                      <p>
                        <span className="font-medium">Rationale:</span>{' '}
                        {String((sweep.recommendation as Record<string, unknown>).rationale)}
                      </p>
                    )}
                    {String((sweep.recommendation as Record<string, unknown>).recommended_model ?? '') === '' && (
                      <pre className="whitespace-pre-wrap text-xs">
                        {JSON.stringify(sweep.recommendation, null, 2)}
                      </pre>
                    )}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* Placeholder when no sweep is active */}
      {!activeSweepId && !showForm && (
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">
          No active sweep. Start a new model sweep to compare models across quality, cost, and
          latency dimensions.
        </div>
      )}
    </div>
  )
}
