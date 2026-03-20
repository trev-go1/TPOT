import { useProjectStore } from '@/store/projectStore'
import { useCostMetrics } from '@/hooks/useMetrics'
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'
import type { CostAggregation } from '@/types'

const STEP_COLORS: Record<string, string> = {
  translation: '#6366f1',
  judge: '#8b5cf6',
  sandbox_replay: '#ec4899',
  sweep: '#f59e0b',
}

const STEP_LABELS: Record<string, string> = {
  translation: 'Translation',
  judge: 'Judge',
  sandbox_replay: 'Sandbox',
  sweep: 'Sweep',
}

function buildCostOverTimeData(aggregations: CostAggregation[]) {
  // Group by step and produce a pseudo time series
  // Since the API returns aggregations, we use model_id + step as the key
  // For the area chart, we show per-step totals
  const byStep: Record<string, number> = {}
  for (const agg of aggregations) {
    const stepKey = agg.step || 'other'
    byStep[stepKey] = (byStep[stepKey] || 0) + agg.total_cost_usd
  }

  return Object.entries(byStep).map(([step, cost]) => ({
    step: STEP_LABELS[step] || step,
    cost,
  }))
}

export function CostDashboardPage() {
  const projectId = useProjectStore((s) => s.currentProjectId)

  const { data, isLoading, isError, error } = useCostMetrics(projectId)

  if (!projectId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-gray-500">
        Select a project to view cost metrics.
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
        <h2 className="text-xl font-semibold text-gray-900">Costs</h2>
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load cost metrics: {error instanceof Error ? error.message : 'Unknown error'}
        </div>
      </div>
    )
  }

  const aggregations = data?.aggregations ?? []

  if (aggregations.length === 0) {
    return (
      <div className="space-y-4">
        <h2 className="text-xl font-semibold text-gray-900">Costs</h2>
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">
          No cost data available yet. Costs are tracked as traces are processed.
        </div>
      </div>
    )
  }

  // Build chart data
  const costByStep = buildCostOverTimeData(aggregations)
  const steps = [...new Set(aggregations.map((a) => a.step))]

  // Build stacked area chart data: group by model, show per-step breakdown
  const byModel = new Map<string, CostAggregation[]>()
  for (const agg of aggregations) {
    const key = agg.model_id || 'unknown'
    if (!byModel.has(key)) byModel.set(key, [])
    byModel.get(key)!.push(agg)
  }

  const modelRows = Array.from(byModel.entries()).map(([modelId, aggs]) => {
    const totalTokens = aggs.reduce(
      (sum, a) => sum + a.total_input_tokens + a.total_output_tokens,
      0,
    )
    const totalCost = aggs.reduce((sum, a) => sum + a.total_cost_usd, 0)
    const avgLatency =
      aggs.reduce((sum, a) => sum + a.avg_latency_ms * a.call_count, 0) /
      Math.max(aggs.reduce((sum, a) => sum + a.call_count, 0), 1)
    const callCount = aggs.reduce((sum, a) => sum + a.call_count, 0)

    return { modelId, totalTokens, totalCost, avgLatency, callCount }
  })

  // Sort by total cost descending
  modelRows.sort((a, b) => b.totalCost - a.totalCost)

  // Quality per dollar: we approximate with inverse cost (lower cost = better efficiency)
  // In a real scenario this would use mean score / cost, but we only have cost data here
  const efficiencyRows = modelRows
    .filter((m) => m.totalCost > 0)
    .map((m) => ({
      ...m,
      costPerCall: m.totalCost / Math.max(m.callCount, 1),
    }))
    .sort((a, b) => a.costPerCall - b.costPerCall)

  // Build stacked area data for the chart
  const stackedData = costByStep.map((item) => {
    const row: Record<string, unknown> = { step: item.step, total: item.cost }
    return row
  })

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold text-gray-900">Costs</h2>

      {/* Section 1: Cost by Step area chart */}
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <h3 className="mb-4 text-sm font-semibold text-gray-900">Cost by Step</h3>
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={costByStep} margin={{ top: 10, right: 30, bottom: 10, left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="step" tick={{ fontSize: 12 }} />
            <YAxis
              tick={{ fontSize: 12 }}
              label={{
                value: 'Cost ($)',
                angle: -90,
                position: 'insideLeft',
                style: { fontSize: 12 },
              }}
            />
            <Tooltip
              formatter={(value) => [`$${Number(value).toFixed(4)}`, 'Cost']}
            />
            <Legend />
            <Area
              type="monotone"
              dataKey="cost"
              name="Cost"
              stroke="#6366f1"
              fill="#6366f1"
              fillOpacity={0.3}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Section 2: Cost Breakdown Table */}
      <div className="rounded-lg border border-gray-200 bg-white">
        <div className="border-b border-gray-200 px-4 py-3">
          <h3 className="text-sm font-semibold text-gray-900">Cost Breakdown by Model</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Model
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Total Tokens
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Total Cost
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Avg Latency
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Call Count
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {modelRows.map((row) => (
                <tr key={row.modelId} className="hover:bg-gray-50">
                  <td className="whitespace-nowrap px-4 py-3 text-sm font-medium text-gray-900">
                    {row.modelId}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                    {row.totalTokens.toLocaleString()}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                    ${row.totalCost.toFixed(4)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                    {row.avgLatency.toFixed(0)}ms
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                    {row.callCount.toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Section 3: Model Efficiency */}
      <div className="rounded-lg border border-gray-200 bg-white">
        <div className="border-b border-gray-200 px-4 py-3">
          <h3 className="text-sm font-semibold text-gray-900">Model Efficiency</h3>
          <p className="mt-0.5 text-xs text-gray-500">
            Sorted by cost per API call (ascending = most efficient)
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Rank
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Model
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Cost / Call
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Total Cost
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Call Count
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {efficiencyRows.map((row, idx) => (
                <tr key={row.modelId} className="hover:bg-gray-50">
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                    {idx + 1}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm font-medium text-gray-900">
                    {row.modelId}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                    ${row.costPerCall.toFixed(6)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                    ${row.totalCost.toFixed(4)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-700">
                    {row.callCount.toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
