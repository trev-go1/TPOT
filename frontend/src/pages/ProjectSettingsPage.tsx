import { useState, useEffect } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useProjectStore } from '@/store/projectStore'
import { useProject } from '@/hooks/useProjects'
import { projectsApi } from '@/api/projects'
import type { AnnotationCategory, ModelPricing } from '@/types'

interface SettingsForm {
  name: string
  description: string
  judge_prompt_path: string
  judge_model_id: string
  quality_floor: number
  annotation_categories: AnnotationCategory[]
  model_pricing: Record<string, ModelPricing>
}

function emptyForm(): SettingsForm {
  return {
    name: '',
    description: '',
    judge_prompt_path: '',
    judge_model_id: '',
    quality_floor: 3.5,
    annotation_categories: [],
    model_pricing: {},
  }
}

export function ProjectSettingsPage() {
  const projectId = useProjectStore((s) => s.currentProjectId)
  const { data: project, isLoading } = useProject(projectId)
  const queryClient = useQueryClient()

  const [form, setForm] = useState<SettingsForm>(emptyForm())
  const [newCatKey, setNewCatKey] = useState('')
  const [newCatLabel, setNewCatLabel] = useState('')
  const [newCatColor, setNewCatColor] = useState('#6366f1')
  const [newPricingModel, setNewPricingModel] = useState('')
  const [newPricingInput, setNewPricingInput] = useState('')
  const [newPricingOutput, setNewPricingOutput] = useState('')
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    if (!project) return
    setForm({
      name: project.name ?? '',
      description: project.description ?? '',
      judge_prompt_path: project.config?.judge_prompt_path ?? '',
      judge_model_id: project.config?.judge_model_id ?? '',
      quality_floor: project.config?.quality_floor ?? 3.5,
      annotation_categories: project.config?.annotation_categories ?? [],
      model_pricing: project.config?.model_pricing ?? {},
    })
  }, [project])

  const saveMutation = useMutation({
    mutationFn: () => {
      const payload: Record<string, unknown> = {
        name: form.name,
        description: form.description || null,
        config: {
          ...project?.config,
          judge_prompt_path: form.judge_prompt_path || null,
          judge_model_id: form.judge_model_id || null,
          quality_floor: form.quality_floor,
          annotation_categories: form.annotation_categories,
          model_pricing: form.model_pricing,
        },
      }
      return projectsApi.update(projectId!, payload as any)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['project', projectId] })
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    },
  })

  if (!projectId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-gray-500">
        Select a project to view settings.
      </div>
    )
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
      </div>
    )
  }

  function addCategory() {
    if (!newCatKey.trim() || !newCatLabel.trim()) return
    setForm({
      ...form,
      annotation_categories: [
        ...form.annotation_categories,
        { key: newCatKey.trim(), label: newCatLabel.trim(), color: newCatColor },
      ],
    })
    setNewCatKey('')
    setNewCatLabel('')
    setNewCatColor('#6366f1')
  }

  function removeCategory(key: string) {
    setForm({
      ...form,
      annotation_categories: form.annotation_categories.filter((c) => c.key !== key),
    })
  }

  function addPricing() {
    if (!newPricingModel.trim()) return
    const inputPer1k = parseFloat(newPricingInput) || 0
    const outputPer1k = parseFloat(newPricingOutput) || 0
    setForm({
      ...form,
      model_pricing: {
        ...form.model_pricing,
        [newPricingModel.trim()]: { input_per_1k: inputPer1k, output_per_1k: outputPer1k },
      },
    })
    setNewPricingModel('')
    setNewPricingInput('')
    setNewPricingOutput('')
  }

  function removePricing(modelId: string) {
    const updated = { ...form.model_pricing }
    delete updated[modelId]
    setForm({ ...form, model_pricing: updated })
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    saveMutation.mutate()
  }

  const inputClass =
    'rounded-md border border-gray-300 px-3 py-1.5 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500'

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold text-gray-900">Project Settings</h2>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Basic Info */}
        <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-4">
          <h3 className="text-sm font-semibold text-gray-900">Basic Info</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Project Name</label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className={inputClass}
              />
            </div>
            <div className="flex flex-col gap-1 sm:col-span-2">
              <label className="text-xs font-medium text-gray-500">Description</label>
              <textarea
                rows={2}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className={`${inputClass} resize-y`}
              />
            </div>
          </div>
        </div>

        {/* Judge Configuration */}
        <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-4">
          <h3 className="text-sm font-semibold text-gray-900">Judge Configuration</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Judge Prompt Path</label>
              <input
                type="text"
                value={form.judge_prompt_path}
                onChange={(e) => setForm({ ...form, judge_prompt_path: e.target.value })}
                placeholder="e.g. prompts/judge.txt"
                className={inputClass}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Judge Model ID</label>
              <input
                type="text"
                value={form.judge_model_id}
                onChange={(e) => setForm({ ...form, judge_model_id: e.target.value })}
                placeholder="e.g. gpt-4o"
                className={inputClass}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Quality Floor</label>
              <input
                type="number"
                step={0.1}
                min={1}
                max={5}
                value={form.quality_floor}
                onChange={(e) =>
                  setForm({ ...form, quality_floor: parseFloat(e.target.value) || 3.5 })
                }
                className={`${inputClass} w-24`}
              />
            </div>
          </div>
        </div>

        {/* Annotation Categories */}
        <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-4">
          <h3 className="text-sm font-semibold text-gray-900">Annotation Categories</h3>

          {form.annotation_categories.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {form.annotation_categories.map((cat) => (
                <span
                  key={cat.key}
                  className="inline-flex items-center gap-1.5 rounded-full border border-gray-200 bg-white px-3 py-1 text-xs font-medium text-gray-700"
                >
                  <span
                    className="inline-block h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: cat.color }}
                  />
                  {cat.label}
                  <button
                    type="button"
                    onClick={() => removeCategory(cat.key)}
                    className="ml-1 text-gray-400 hover:text-red-500"
                  >
                    &times;
                  </button>
                </span>
              ))}
            </div>
          )}

          <div className="flex flex-wrap items-end gap-2">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Key</label>
              <input
                type="text"
                value={newCatKey}
                onChange={(e) => setNewCatKey(e.target.value)}
                placeholder="e.g. mistranslation"
                className={`${inputClass} w-36`}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Label</label>
              <input
                type="text"
                value={newCatLabel}
                onChange={(e) => setNewCatLabel(e.target.value)}
                placeholder="e.g. Mistranslation"
                className={`${inputClass} w-36`}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Color</label>
              <input
                type="color"
                value={newCatColor}
                onChange={(e) => setNewCatColor(e.target.value)}
                className="h-[34px] w-10 cursor-pointer rounded border border-gray-300"
              />
            </div>
            <button
              type="button"
              onClick={addCategory}
              disabled={!newCatKey.trim() || !newCatLabel.trim()}
              className="rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
            >
              Add
            </button>
          </div>
        </div>

        {/* Model Pricing */}
        <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-4">
          <h3 className="text-sm font-semibold text-gray-900">Model Pricing</h3>

          {Object.keys(form.model_pricing).length > 0 && (
            <div className="overflow-hidden rounded-lg border border-gray-200">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Model
                    </th>
                    <th className="px-4 py-2 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Input $/1K
                    </th>
                    <th className="px-4 py-2 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Output $/1K
                    </th>
                    <th className="px-4 py-2 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {Object.entries(form.model_pricing).map(([modelId, pricing]) => (
                    <tr key={modelId} className="hover:bg-gray-50">
                      <td className="whitespace-nowrap px-4 py-2 text-sm font-medium text-gray-900">
                        {modelId}
                      </td>
                      <td className="whitespace-nowrap px-4 py-2 text-sm text-gray-700">
                        ${pricing.input_per_1k.toFixed(4)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-2 text-sm text-gray-700">
                        ${pricing.output_per_1k.toFixed(4)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-2 text-sm">
                        <button
                          type="button"
                          onClick={() => removePricing(modelId)}
                          className="text-red-500 hover:text-red-700 text-xs"
                        >
                          Remove
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex flex-wrap items-end gap-2">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Model ID</label>
              <input
                type="text"
                value={newPricingModel}
                onChange={(e) => setNewPricingModel(e.target.value)}
                placeholder="e.g. gpt-4o"
                className={`${inputClass} w-40`}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Input $/1K tokens</label>
              <input
                type="number"
                step={0.0001}
                min={0}
                value={newPricingInput}
                onChange={(e) => setNewPricingInput(e.target.value)}
                placeholder="0.005"
                className={`${inputClass} w-28`}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-gray-500">Output $/1K tokens</label>
              <input
                type="number"
                step={0.0001}
                min={0}
                value={newPricingOutput}
                onChange={(e) => setNewPricingOutput(e.target.value)}
                placeholder="0.015"
                className={`${inputClass} w-28`}
              />
            </div>
            <button
              type="button"
              onClick={addPricing}
              disabled={!newPricingModel.trim()}
              className="rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
            >
              Add
            </button>
          </div>
        </div>

        {/* Save */}
        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={saveMutation.isPending}
            className="rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50"
          >
            {saveMutation.isPending ? 'Saving...' : 'Save Settings'}
          </button>

          {saved && (
            <span className="text-sm text-green-600">Settings saved successfully.</span>
          )}

          {saveMutation.isError && (
            <span className="text-sm text-red-600">
              {saveMutation.error instanceof Error
                ? saveMutation.error.message
                : 'Failed to save'}
            </span>
          )}
        </div>
      </form>
    </div>
  )
}
