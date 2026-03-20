import { useMutation, useQueryClient } from '@tanstack/react-query'
import { annotationsApi } from '@/api/annotations'
import type { AnnotationCategory } from '@/types'

interface LabelChipsProps {
  categories: AnnotationCategory[]
  activeLabels: string[]
  traceId: string
  projectId: string
}

export function LabelChips({ categories, activeLabels, traceId, projectId }: LabelChipsProps) {
  const queryClient = useQueryClient()

  const toggleLabel = useMutation({
    mutationFn: (labelKey: string) => {
      const isActive = activeLabels.includes(labelKey)
      if (isActive) {
        // For now, create a new annotation removing the label
        // In a full implementation, this would update existing annotations
        return annotationsApi.create(projectId, {
          trace_id: traceId,
          labels: activeLabels.filter((l) => l !== labelKey),
        })
      } else {
        return annotationsApi.create(projectId, {
          trace_id: traceId,
          labels: [...activeLabels, labelKey],
        })
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['traces-explore'] })
    },
  })

  if (categories.length === 0) {
    return (
      <div>
        <h4 className="text-xs font-medium text-gray-500">Labels</h4>
        <p className="mt-1 text-xs text-gray-400">
          No annotation categories configured for this project.
        </p>
      </div>
    )
  }

  return (
    <div>
      <h4 className="mb-2 text-xs font-medium text-gray-500">Labels</h4>
      <div className="flex flex-wrap gap-1.5">
        {categories.map((cat) => {
          const isActive = activeLabels.includes(cat.key)
          return (
            <button
              key={cat.key}
              onClick={() => toggleLabel.mutate(cat.key)}
              disabled={toggleLabel.isPending}
              className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium transition-colors ${
                isActive
                  ? 'ring-2 ring-offset-1'
                  : 'opacity-60 hover:opacity-100'
              }`}
              style={{
                backgroundColor: `${cat.color}20`,
                color: cat.color,
                ...(isActive ? { ringColor: cat.color } : {}),
              }}
            >
              {cat.label}
            </button>
          )
        })}
      </div>
    </div>
  )
}
