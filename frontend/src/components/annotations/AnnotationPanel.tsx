import type { Annotation, AnnotationCategory } from '@/types'
import { CommentThread } from './CommentThread'
import { LabelChips } from './LabelChips'
import { HumanScoring } from './HumanScoring'

interface AnnotationPanelProps {
  annotations: Annotation[]
  categories: AnnotationCategory[]
  dimensions: string[]
  traceId: string
  projectId: string
}

export function AnnotationPanel({
  annotations,
  categories,
  dimensions,
  traceId,
  projectId,
}: AnnotationPanelProps) {
  return (
    <div className="space-y-4 rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="text-sm font-semibold text-gray-900">
        Annotations ({annotations.length})
      </h3>

      <LabelChips
        categories={categories}
        activeLabels={annotations.flatMap((a) => a.labels)}
        traceId={traceId}
        projectId={projectId}
      />

      <CommentThread
        annotations={annotations}
        traceId={traceId}
        projectId={projectId}
      />

      <HumanScoring
        annotations={annotations}
        dimensions={dimensions}
        traceId={traceId}
        projectId={projectId}
      />
    </div>
  )
}
