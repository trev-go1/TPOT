import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { annotationsApi } from '@/api/annotations'
import type { Annotation, HumanScore } from '@/types'

interface HumanScoringProps {
  annotations: Annotation[]
  dimensions: string[]
  traceId: string
  projectId: string
}

export function HumanScoring({ annotations, dimensions, traceId, projectId }: HumanScoringProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [scores, setScores] = useState<Record<string, { score: number; why: string }>>({})
  const queryClient = useQueryClient()

  const submitScores = useMutation({
    mutationFn: () => {
      const humanScores: Record<string, HumanScore> = {}
      for (const [dim, val] of Object.entries(scores)) {
        if (val.score > 0) {
          humanScores[dim] = { score: val.score, why: val.why }
        }
      }
      return annotationsApi.create(projectId, {
        trace_id: traceId,
        human_scores: humanScores,
      })
    },
    onSuccess: () => {
      setScores({})
      queryClient.invalidateQueries({ queryKey: ['traces-explore'] })
    },
  })

  // Collect existing human scores from annotations
  const existingScores = annotations
    .filter((a) => a.human_scores && Object.keys(a.human_scores).length > 0)
    .flatMap((a) =>
      Object.entries(a.human_scores!).map(([dim, hs]) => ({
        annotator: a.annotator,
        dimension: dim,
        ...hs,
      }))
    )

  if (dimensions.length === 0) {
    return null
  }

  return (
    <div>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-1 text-xs font-medium text-gray-500 hover:text-gray-700"
      >
        <span>{isOpen ? '\u25BC' : '\u25B6'}</span>
        Human Scoring ({existingScores.length} scores)
      </button>

      {isOpen && (
        <div className="mt-2 space-y-3">
          {/* Existing human scores */}
          {existingScores.length > 0 && (
            <div className="space-y-1">
              {existingScores.map((s, i) => (
                <div key={i} className="flex items-center gap-2 text-xs">
                  <span className="font-medium text-gray-700">{s.dimension}:</span>
                  <span className="text-gray-900">{s.score}/5</span>
                  <span className="text-gray-500">by {s.annotator}</span>
                  {s.why && <span className="text-gray-400">- {s.why}</span>}
                </div>
              ))}
            </div>
          )}

          {/* Score input form */}
          <div className="space-y-2 rounded border border-gray-100 bg-gray-50 p-3">
            <h5 className="text-xs font-medium text-gray-700">Add Human Scores</h5>
            {dimensions.map((dim) => (
              <div key={dim} className="flex items-center gap-2">
                <span className="w-32 text-xs text-gray-600">{dim}</span>
                <select
                  value={scores[dim]?.score ?? ''}
                  onChange={(e) =>
                    setScores((prev) => ({
                      ...prev,
                      [dim]: { ...prev[dim], score: parseInt(e.target.value) || 0, why: prev[dim]?.why ?? '' },
                    }))
                  }
                  className="rounded border border-gray-300 px-2 py-1 text-xs"
                >
                  <option value="">--</option>
                  {[1, 2, 3, 4, 5].map((v) => (
                    <option key={v} value={v}>
                      {v}
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  placeholder="Reason..."
                  value={scores[dim]?.why ?? ''}
                  onChange={(e) =>
                    setScores((prev) => ({
                      ...prev,
                      [dim]: { ...prev[dim], score: prev[dim]?.score ?? 0, why: e.target.value },
                    }))
                  }
                  className="flex-1 rounded border border-gray-300 px-2 py-1 text-xs"
                />
              </div>
            ))}
            <button
              onClick={() => submitScores.mutate()}
              disabled={submitScores.isPending || Object.values(scores).every((s) => !s.score)}
              className="rounded bg-indigo-600 px-3 py-1 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {submitScores.isPending ? 'Saving...' : 'Save Scores'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
