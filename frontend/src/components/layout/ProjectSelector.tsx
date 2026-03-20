import { useProjects } from '@/hooks/useProjects'
import { useProjectStore } from '@/store/projectStore'

const envBadgeColors: Record<string, string> = {
  production: 'bg-green-100 text-green-800',
  qa: 'bg-yellow-100 text-yellow-800',
  dev: 'bg-gray-100 text-gray-600',
}

export function ProjectSelector() {
  const { data, isLoading } = useProjects()
  const { currentProjectId, setProject } = useProjectStore()

  if (isLoading) {
    return (
      <div className="h-8 w-48 animate-pulse rounded bg-gray-200" />
    )
  }

  const projects = data?.projects ?? []

  return (
    <div className="flex items-center gap-2">
      <select
        value={currentProjectId ?? ''}
        onChange={(e) => setProject(e.target.value)}
        className="rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-700 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
      >
        <option value="" disabled>
          Select project...
        </option>
        {projects.map((p) => (
          <option key={p.id} value={p.id}>
            {p.name}
          </option>
        ))}
      </select>
      {currentProjectId && (() => {
        const project = projects.find((p) => p.id === currentProjectId)
        const env = project?.environment ?? 'dev'
        const colorClass = envBadgeColors[env] ?? envBadgeColors.dev
        return (
          <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${colorClass}`}>
            {env}
          </span>
        )
      })()}
    </div>
  )
}
