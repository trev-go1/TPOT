import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface ProjectState {
  currentProjectId: string | null
  setProject: (id: string) => void
}

export const useProjectStore = create<ProjectState>()(
  persist(
    (set) => ({
      currentProjectId: null,
      setProject: (id) => set({ currentProjectId: id }),
    }),
    { name: 'tpot-project' }
  )
)
