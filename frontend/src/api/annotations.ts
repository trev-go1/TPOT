import { apiFetch } from './client'
import type { Annotation, HumanScore } from '@/types'

export interface AnnotationCreatePayload {
  trace_id: string
  judge_result_id?: string | null
  comment?: string | null
  labels?: string[]
  human_scores?: Record<string, HumanScore>
}

export interface AnnotationUpdatePayload {
  comment?: string | null
  labels?: string[] | null
  human_scores?: Record<string, HumanScore> | null
}

export const annotationsApi = {
  list: (projectId: string, params?: { trace_id?: string; label?: string; annotator?: string }) => {
    const searchParams = new URLSearchParams()
    if (params?.trace_id) searchParams.set('trace_id', params.trace_id)
    if (params?.label) searchParams.set('label', params.label)
    if (params?.annotator) searchParams.set('annotator', params.annotator)
    const qs = searchParams.toString()
    return apiFetch<{ total: number; annotations: Annotation[] }>(
      `/api/v1/projects/${projectId}/annotations${qs ? `?${qs}` : ''}`
    )
  },

  create: (projectId: string, data: AnnotationCreatePayload) =>
    apiFetch<Annotation>(`/api/v1/projects/${projectId}/annotations`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (projectId: string, annotationId: string, data: AnnotationUpdatePayload) =>
    apiFetch<Annotation>(`/api/v1/projects/${projectId}/annotations/${annotationId}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  delete: (projectId: string, annotationId: string) =>
    apiFetch<void>(`/api/v1/projects/${projectId}/annotations/${annotationId}`, {
      method: 'DELETE',
    }),
}
