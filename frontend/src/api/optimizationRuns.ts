import { apiFetch } from './client'
import type { OptimizationRun } from '@/types'

export const optimizationRunsApi = {
  list: (projectId: string) =>
    apiFetch<{ total: number; runs: OptimizationRun[] }>(`/api/v1/projects/${projectId}/optimization-runs`),
  get: (projectId: string, runId: string) =>
    apiFetch<OptimizationRun>(`/api/v1/projects/${projectId}/optimization-runs/${runId}`),
  create: (projectId: string, data: any) =>
    apiFetch<{ run_id: string }>(`/api/v1/projects/${projectId}/optimization-runs`, { method: 'POST', body: JSON.stringify(data) }),
  approve: (projectId: string, runId: string) =>
    apiFetch(`/api/v1/projects/${projectId}/optimization-runs/${runId}/approve`, { method: 'POST' }),
  reject: (projectId: string, runId: string) =>
    apiFetch(`/api/v1/projects/${projectId}/optimization-runs/${runId}/reject`, { method: 'POST' }),
}
