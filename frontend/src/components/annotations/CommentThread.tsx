import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { annotationsApi } from '@/api/annotations'
import type { Annotation } from '@/types'

interface CommentThreadProps {
  annotations: Annotation[]
  traceId: string
  projectId: string
}

export function CommentThread({ annotations, traceId, projectId }: CommentThreadProps) {
  const [newComment, setNewComment] = useState('')
  const queryClient = useQueryClient()

  const addComment = useMutation({
    mutationFn: () =>
      annotationsApi.create(projectId, {
        trace_id: traceId,
        comment: newComment,
      }),
    onSuccess: () => {
      setNewComment('')
      queryClient.invalidateQueries({ queryKey: ['traces-explore'] })
    },
  })

  const commentsOnly = annotations.filter((a) => a.comment)

  return (
    <div className="space-y-3">
      <h4 className="text-xs font-medium text-gray-500">Comments</h4>

      {commentsOnly.length === 0 && (
        <p className="text-xs text-gray-400">No comments yet.</p>
      )}

      <div className="space-y-2">
        {commentsOnly.map((annotation) => (
          <div
            key={annotation.annotation_id}
            className="rounded border border-gray-100 bg-gray-50 p-2"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-gray-700">
                {annotation.annotator}
              </span>
              <span className="text-xs text-gray-400">
                {new Date(annotation.created_at).toLocaleString()}
              </span>
            </div>
            <p className="mt-1 text-sm text-gray-800">{annotation.comment}</p>
          </div>
        ))}
      </div>

      <div className="flex gap-2">
        <input
          type="text"
          placeholder="Add a comment..."
          value={newComment}
          onChange={(e) => setNewComment(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && newComment.trim()) {
              addComment.mutate()
            }
          }}
          className="flex-1 rounded-md border border-gray-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
        />
        <button
          onClick={() => addComment.mutate()}
          disabled={!newComment.trim() || addComment.isPending}
          className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          {addComment.isPending ? '...' : 'Add'}
        </button>
      </div>
    </div>
  )
}
