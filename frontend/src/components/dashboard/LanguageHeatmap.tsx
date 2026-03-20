import { useNavigate } from 'react-router-dom'
import { useQualityMetrics } from '@/hooks/useMetrics'
import type { MetricAggregation } from '@/types'

interface LanguageHeatmapProps {
  projectId: string
  since?: string
  until?: string
}

function cellBg(mean: number): string {
  if (mean >= 4.0) return 'bg-green-100 text-green-800'
  if (mean >= 3.0) return 'bg-yellow-100 text-yellow-800'
  return 'bg-red-100 text-red-800'
}

function abbreviateDimension(dim: string): string {
  const abbrevMap: Record<string, string> = {
    accuracy: 'ACC',
    fluency: 'FLU',
    terminology: 'TRM',
    style: 'STY',
    completeness: 'CMP',
    locale_conventions: 'LOC',
    grammar: 'GRM',
    consistency: 'CON',
    formatting: 'FMT',
  }
  return abbrevMap[dim] ?? dim.slice(0, 3).toUpperCase()
}

export function LanguageHeatmap({ projectId, since, until }: LanguageHeatmapProps) {
  const navigate = useNavigate()
  const { data, isLoading } = useQualityMetrics(projectId, {
    group_by: 'language,dimension',
    since,
    until,
  })

  if (isLoading) {
    return (
      <div className="animate-pulse rounded-lg border border-gray-200 bg-white p-6">
        <div className="h-48 rounded bg-gray-100" />
      </div>
    )
  }

  const aggregations = data?.aggregations ?? []

  if (aggregations.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white px-6 py-12 text-center text-sm text-gray-500">
        No judge results yet.
      </div>
    )
  }

  // Build a map: language -> dimension -> aggregation
  const languages = new Set<string>()
  const dimensions = new Set<string>()
  const lookup = new Map<string, MetricAggregation>()

  for (const agg of aggregations) {
    const lang = agg.language ?? 'unknown'
    const dim = agg.dimension ?? 'unknown'
    languages.add(lang)
    dimensions.add(dim)
    lookup.set(`${lang}|${dim}`, agg)
  }

  const sortedLanguages = [...languages].sort()
  const sortedDimensions = [...dimensions].sort()

  function handleCellClick(language: string, dimension: string) {
    const params = new URLSearchParams()
    params.set('language', language)
    params.set('dimension', dimension)
    navigate(`/traces?${params.toString()}`)
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="border-b border-gray-200 bg-gray-50">
            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">
              Language
            </th>
            {sortedDimensions.map((dim) => (
              <th
                key={dim}
                className="px-3 py-2 text-center text-xs font-medium text-gray-500"
                title={dim.replace(/_/g, ' ')}
              >
                {abbreviateDimension(dim)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {sortedLanguages.map((lang) => (
            <tr key={lang} className="hover:bg-gray-50">
              <td className="whitespace-nowrap px-3 py-2 font-mono text-xs font-medium text-gray-700">
                {lang}
              </td>
              {sortedDimensions.map((dim) => {
                const agg = lookup.get(`${lang}|${dim}`)
                if (!agg) {
                  return (
                    <td
                      key={dim}
                      className="px-3 py-2 text-center text-xs text-gray-300"
                    >
                      --
                    </td>
                  )
                }
                return (
                  <td
                    key={dim}
                    className={`cursor-pointer px-3 py-2 text-center text-xs font-medium ${cellBg(agg.mean)}`}
                    onClick={() => handleCellClick(lang, dim)}
                    title={`${lang} / ${dim}: ${agg.mean.toFixed(2)} (${agg.count} samples)`}
                  >
                    {agg.mean.toFixed(2)}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
