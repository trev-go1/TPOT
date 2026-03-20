import { useQuery } from '@tanstack/react-query'
import { metricsApi, type MetricsParams } from '@/api/metrics'
import type { OptimizationRun } from '@/types'
import { apiFetch } from '@/api/client'

export function useQualityMetrics(
  projectId: string | null,
  params: MetricsParams = {},
) {
  return useQuery({
    queryKey: ['metrics', projectId, params],
    queryFn: () => metricsApi.getQuality(projectId!, params),
    enabled: !!projectId,
  })
}

export function useCostMetrics(
  projectId: string | null,
  params: MetricsParams = {},
) {
  return useQuery({
    queryKey: ['cost-metrics', projectId, params],
    queryFn: () => metricsApi.getCosts(projectId!, params),
    enabled: !!projectId,
  })
}

export function useOptimizationRuns(projectId: string | null) {
  return useQuery({
    queryKey: ['optimization-runs', projectId],
    queryFn: () =>
      apiFetch<{ runs: OptimizationRun[] }>(
        `/api/v1/projects/${projectId!}/optimization-runs`,
      ),
    enabled: !!projectId,
  })
}
