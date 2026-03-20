import { apiFetch } from './client'
import type { Trace, TraceExploreItem } from '@/types'

export interface TraceListParams {
  language?: string
  content_type?: string
  source?: string
  since?: string
  until?: string
  limit?: number
  offset?: number
}

export interface TraceExploreParams extends TraceListParams {
  min_score?: number
  max_score?: number
  label?: string
  has_annotations?: boolean
  search?: string
}

function toQueryString(params: object): string {
  const searchParams = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      searchParams.set(key, String(value))
    }
  }
  const qs = searchParams.toString()
  return qs ? `?${qs}` : ''
}

export const tracesApi = {
  list: (projectId: string, params: TraceListParams = {}) =>
    apiFetch<{ total: number; traces: Trace[] }>(
      `/api/v1/projects/${projectId}/traces${toQueryString(params)}`
    ),

  explore: (projectId: string, params: TraceExploreParams = {}) =>
    apiFetch<{ total: number; traces: TraceExploreItem[] }>(
      `/api/v1/projects/${projectId}/traces/explore${toQueryString(params)}`
    ),

  get: (projectId: string, traceId: string) =>
    apiFetch<Trace>(`/api/v1/projects/${projectId}/traces/${traceId}`),
}
