import { apiFetch } from './client'
import type { JudgeTDDRun } from '@/types'

export const judgeTddApi = {
  create: (projectId: string, data: any) =>
    apiFetch<{ tdd_run_id: string }>(`/api/v1/projects/${projectId}/judge-tdd`, { method: 'POST', body: JSON.stringify(data) }),
  get: (projectId: string, runId: string) =>
    apiFetch<JudgeTDDRun>(`/api/v1/projects/${projectId}/judge-tdd/${runId}`),
  codeTrace: (projectId: string, traceId: string, data: any) =>
    apiFetch(`/api/v1/projects/${projectId}/traces/${traceId}/code`, { method: 'POST', body: JSON.stringify(data) }),
}
