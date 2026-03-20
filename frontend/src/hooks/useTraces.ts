import { useQuery } from '@tanstack/react-query'
import { tracesApi, type TraceListParams, type TraceExploreParams } from '@/api/traces'

export function useTraces(projectId: string | null, filters: TraceListParams = {}) {
  return useQuery({
    queryKey: ['traces', projectId, filters],
    queryFn: () => tracesApi.list(projectId!, filters),
    enabled: !!projectId,
  })
}

export function useTraceExplore(projectId: string | null, filters: TraceExploreParams = {}) {
  return useQuery({
    queryKey: ['traces-explore', projectId, filters],
    queryFn: () => tracesApi.explore(projectId!, filters),
    enabled: !!projectId,
  })
}
