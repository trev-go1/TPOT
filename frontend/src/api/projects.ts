import { apiFetch } from './client'
import type { Project } from '@/types'

export const projectsApi = {
  list: () => apiFetch<{ projects: Project[] }>('/api/v1/projects'),
  get: (id: string) => apiFetch<Project>(`/api/v1/projects/${id}`),
  create: (data: Partial<Project>) =>
    apiFetch<Project>('/api/v1/projects', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id: string, data: Partial<Project>) =>
    apiFetch<Project>(`/api/v1/projects/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
}
