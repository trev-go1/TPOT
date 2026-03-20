interface ScoreBadgeProps {
  score: number | string | null | undefined
}

export function ScoreBadge({ score }: ScoreBadgeProps) {
  if (score === null || score === undefined || score === 'NA') {
    return (
      <span className="inline-flex items-center rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-600">
        NA
      </span>
    )
  }

  const numScore = typeof score === 'string' ? parseFloat(score) : score

  if (isNaN(numScore)) {
    return (
      <span className="inline-flex items-center rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-600">
        NA
      </span>
    )
  }

  let colorClass: string
  if (numScore >= 4.0) {
    colorClass = 'bg-green-100 text-green-800'
  } else if (numScore >= 3.0) {
    colorClass = 'bg-yellow-100 text-yellow-800'
  } else {
    colorClass = 'bg-red-100 text-red-800'
  }

  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${colorClass}`}>
      {numScore.toFixed(1)}
    </span>
  )
}
