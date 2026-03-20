import { apiFetch } from './client'
import type { MetricAggregation, CostAggregation } from '@/types'

export interface MetricsParams {
  group_by?: string
  since?: string
  until?: string
}

export const metricsApi = {
  getQuality: (projectId: string, params: MetricsParams = {}) => {
    const searchParams = new URLSearchParams()
    if (params.group_by) searchParams.set('group_by', params.group_by)
    if (params.since) searchParams.set('since', params.since)
    if (params.until) searchParams.set('until', params.until)
    const qs = searchParams.toString()
    return apiFetch<{ aggregations: MetricAggregation[] }>(
      `/api/v1/projects/${projectId}/metrics${qs ? `?${qs}` : ''}`
    )
  },

  getCosts: (projectId: string, params: MetricsParams = {}) => {
    const searchParams = new URLSearchParams()
    if (params.group_by) searchParams.set('group_by', params.group_by)
    if (params.since) searchParams.set('since', params.since)
    if (params.until) searchParams.set('until', params.until)
    const qs = searchParams.toString()
    return apiFetch<{ aggregations: CostAggregation[] }>(
      `/api/v1/projects/${projectId}/cost-metrics${qs ? `?${qs}` : ''}`
    )
  },
}
