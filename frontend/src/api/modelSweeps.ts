import { apiFetch } from './client'
import type { ModelSweep } from '@/types'

export const modelSweepsApi = {
  create: (projectId: string, data: any) =>
    apiFetch<{ sweep_id: string }>(`/api/v1/projects/${projectId}/model-sweeps`, { method: 'POST', body: JSON.stringify(data) }),
  get: (projectId: string, sweepId: string) =>
    apiFetch<ModelSweep>(`/api/v1/projects/${projectId}/model-sweeps/${sweepId}`),
}
