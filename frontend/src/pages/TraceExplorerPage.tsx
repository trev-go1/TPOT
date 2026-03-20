import { useState } from 'react'
import { useProjectStore } from '@/store/projectStore'
import { useProject } from '@/hooks/useProjects'
import { useTraceExplore } from '@/hooks/useTraces'
import type { TraceExploreParams } from '@/api/traces'
import { TraceFilters } from '@/components/traces/TraceFilters'
import { TraceTable } from '@/components/traces/TraceTable'
import { TraceDetail } from '@/components/traces/TraceDetail'
import { AnnotationPanel } from '@/components/annotations/AnnotationPanel'

export function TraceExplorerPage() {
  const projectId = useProjectStore((s) => s.currentProjectId)
  const { data: project } = useProject(projectId)
  const [filters, setFilters] = useState<TraceExploreParams>({})
  const [selectedTraceId, setSelectedTraceId] = useState<string | null>(null)

  const { data, isLoading, isError, error } = useTraceExplore(projectId, filters)

  if (!projectId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-gray-500">
        Select a project to explore traces.
      </div>
    )
  }

  const traces = data?.traces ?? []
  const selectedTrace = traces.find((t) => t.trace_id === selectedTraceId) ?? null
  const categories = project?.config?.annotation_categories ?? []
  const dimensions = project?.config?.dimensions ?? []

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold text-gray-900">Trace Explorer</h2>
        {data && (
          <span className="text-sm text-gray-500">
            {data.total.toLocaleString()} trace{data.total !== 1 ? 's' : ''}
          </span>
        )}
      </div>

      <TraceFilters onApply={setFilters} />

      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
        </div>
      )}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load traces: {error instanceof Error ? error.message : 'Unknown error'}
        </div>
      )}

      {!isLoading && !isError && (
        <TraceTable
          traces={traces}
          selectedTraceId={selectedTraceId}
          onSelectTrace={(id) =>
            setSelectedTraceId(id === selectedTraceId ? null : id)
          }
        />
      )}

      {selectedTrace && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <TraceDetail trace={selectedTrace} />
          </div>
          <div>
            <AnnotationPanel
              annotations={selectedTrace.annotations}
              categories={categories}
              dimensions={dimensions}
              traceId={selectedTrace.trace_id}
              projectId={projectId}
            />
          </div>
        </div>
      )}
    </div>
  )
}
