interface StatusBadgeProps {
  status: string
}

const statusColors: Record<string, string> = {
  pending: 'bg-gray-100 text-gray-700',
  running: 'bg-blue-100 text-blue-700',
  iterating: 'bg-blue-100 text-blue-700',
  iterating_judge: 'bg-blue-100 text-blue-700',
  coding_traces: 'bg-blue-100 text-blue-700',
  validating: 'bg-indigo-100 text-indigo-700',
  complete: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const colorClass = statusColors[status] ?? 'bg-gray-100 text-gray-700'

  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${colorClass}`}>
      {status.replace(/_/g, ' ')}
    </span>
  )
}
