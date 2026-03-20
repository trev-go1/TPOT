import { AreaChart, Area, BarChart, Bar, ResponsiveContainer } from 'recharts'
import { useQualityMetrics } from '@/hooks/useMetrics'
import type { MetricAggregation } from '@/types'

interface DimensionCardsProps {
  projectId: string
  since?: string
  until?: string
}

function toTitleCase(str: string): string {
  return str
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
}

function scoreColorClasses(mean: number): string {
  if (mean >= 4.0) return 'bg-green-50 text-green-700'
  if (mean >= 3.0) return 'bg-yellow-50 text-yellow-700'
  return 'bg-red-50 text-red-700'
}

function DistributionChart({ distribution }: { distribution: Record<string, number> }) {
  const data = [1, 2, 3, 4, 5].map((score) => ({
    score: String(score),
    count: distribution[String(score)] ?? 0,
  }))

  return (
    <ResponsiveContainer width="100%" height={80}>
      <BarChart data={data} margin={{ top: 4, right: 0, left: 0, bottom: 0 }}>
        <Bar dataKey="count" fill="#94a3b8" radius={[2, 2, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

function SkeletonCard() {
  return (
    <div className="animate-pulse rounded-lg border border-gray-200 bg-white p-4">
      <div className="mb-2 h-4 w-24 rounded bg-gray-200" />
      <div className="mb-3 h-8 w-16 rounded bg-gray-200" />
      <div className="h-20 rounded bg-gray-100" />
      <div className="mt-2 h-3 w-20 rounded bg-gray-200" />
    </div>
  )
}

export function DimensionCards({ projectId, since, until }: DimensionCardsProps) {
  const { data, isLoading } = useQualityMetrics(projectId, {
    group_by: 'dimension',
    since,
    until,
  })

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 9 }).map((_, i) => (
          <SkeletonCard key={i} />
        ))}
      </div>
    )
  }

  const aggregations = data?.aggregations ?? []

  if (aggregations.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white px-6 py-12 text-center text-sm text-gray-500">
        No quality metrics available yet.
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {aggregations.map((agg: MetricAggregation) => (
        <DimensionCard key={agg.dimension} aggregation={agg} />
      ))}
    </div>
  )
}

function DimensionCard({ aggregation }: { aggregation: MetricAggregation }) {
  const { dimension, mean, count, distribution } = aggregation
  const colorClasses = scoreColorClasses(mean)
  const hasDistribution =
    distribution && Object.keys(distribution).length > 0

  return (
    <div className={`rounded-lg border border-gray-200 p-4 ${colorClasses}`}>
      <p className="text-sm font-medium opacity-80">
        {toTitleCase(dimension ?? 'Unknown')}
      </p>
      <p className="mt-1 text-3xl font-bold">{mean.toFixed(2)}</p>

      <div className="mt-3">
        {hasDistribution ? (
          <DistributionChart distribution={distribution} />
        ) : (
          <div className="h-20" />
        )}
      </div>

      <p className="mt-1 text-xs opacity-60">{count} samples</p>
    </div>
  )
}
