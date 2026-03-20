import { Routes, Route, Navigate } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import { DashboardPage } from '@/pages/DashboardPage'
import { TraceExplorerPage } from '@/pages/TraceExplorerPage'
import { OptimizationRunsPage } from '@/pages/OptimizationRunsPage'
import { OptimizationRunDetailPage } from '@/pages/OptimizationRunDetailPage'
import { ModelSweepPage } from '@/pages/ModelSweepPage'
import { JudgeTddPage } from '@/pages/JudgeTddPage'
import { CostDashboardPage } from '@/pages/CostDashboardPage'
import { ProjectSettingsPage } from '@/pages/ProjectSettingsPage'

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/traces" element={<TraceExplorerPage />} />
        <Route path="/optimization" element={<OptimizationRunsPage />} />
        <Route path="/optimization/:runId" element={<OptimizationRunDetailPage />} />
        <Route path="/sweep" element={<ModelSweepPage />} />
        <Route path="/judge-tdd" element={<JudgeTddPage />} />
        <Route path="/costs" element={<CostDashboardPage />} />
        <Route path="/settings" element={<ProjectSettingsPage />} />
      </Routes>
    </AppShell>
  )
}
