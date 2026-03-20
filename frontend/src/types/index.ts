// ─── Project ──────────────────────────────────────────────────────────────────

export interface SystemConfig {
  name: string
  repo_url: string | null
  operation_type: string // translation|classification|generation|extraction|custom
}

export interface ScoreRange {
  min: number
  max: number
  na_allowed: boolean
}

export interface AnnotationCategory {
  key: string
  label: string
  color: string
}

export interface ModelPricing {
  input_per_1k: number
  output_per_1k: number
}

export interface ProjectConfig {
  judge_prompt_path: string | null
  judge_model_id: string | null
  dimensions: string[]
  score_range: ScoreRange
  quality_floor: number
  grouping_dimensions: string[]
  annotation_categories: AnnotationCategory[]
  model_pricing: Record<string, ModelPricing>
  target_repo: string | null
  prompt_directory: string | null
}

export interface Project {
  id: string
  name: string
  slug: string
  description: string | null
  environment: string | null
  system_config: SystemConfig | null
  config: ProjectConfig | null
  created_at: string
  updated_at: string | null
}

// ─── Trace ────────────────────────────────────────────────────────────────────

export interface PromptModule {
  module_type: string
  module_id: string
  module_hash: string
}

export interface Trace {
  trace_id: string
  project_id: string
  timestamp: string
  request_id: string | null
  source: string // production|sandbox|sweep
  source_text: string
  source_language: string
  target_language: string
  content_type: string // text|vtt|json_ui|po|xliff
  system_prompt_version: string | null
  user_prompt_version: string | null
  system_prompt_hash: string | null
  user_prompt_hash: string | null
  model_id: string | null
  model_parameters: Record<string, unknown> | null
  translated_text: string
  content_provider: string | null
  lo_id: string | null
  input_token_count: number | null
  output_token_count: number | null
  latency_ms: number | null
  cost_usd: number | null
  prompt_modules: PromptModule[] | null
  optimization_run_id: string | null
  draft_id: string | null
}

// ─── Judge Result ─────────────────────────────────────────────────────────────

export interface DimensionScore {
  score: number | string // int for 1-5, string for "NA"
  label: string
  why: string
}

export interface JudgeResult {
  judge_result_id: string
  trace_id: string
  project_id: string
  timestamp: string
  assessment_prompt_version: string
  assessment_prompt_hash: string | null
  judge_model_id: string
  judge_input_token_count: number | null
  judge_output_token_count: number | null
  judge_latency_ms: number | null
  judge_cost_usd: number | null
  scores: Record<string, DimensionScore>
  overall_numeric_score: number
  pass_: boolean
  failing_dimensions: string[]
  source_language: string
  target_language: string
  content_type: string
  system_prompt_version: string | null
  user_prompt_version: string | null
}

// ─── Annotation ───────────────────────────────────────────────────────────────

export interface HumanScore {
  score: number
  why: string
}

export interface Annotation {
  annotation_id: string
  project_id: string
  trace_id: string
  judge_result_id: string | null
  created_at: string
  updated_at: string | null
  annotator: string
  comment: string | null
  labels: string[]
  human_scores: Record<string, HumanScore> | null
  tdd_run_id: string | null
  tdd_trace_type: string | null
}

// ─── Issue Report ─────────────────────────────────────────────────────────────

export interface RepresentativeExample {
  trace_id: string
  source_snippet: string
  translated_snippet: string
  judge_score: number
  judge_why: string
}

export interface Issue {
  issue_id: string
  severity: string // high|medium|low
  frequency: number
  dimension: string
  affected_languages: string[]
  affected_content_types: string[]
  description: string
  representative_examples: RepresentativeExample[]
  suggested_prompt_area: string // system_prompt|user_prompt|glossary|language_rules
  current_prompt_version: Record<string, unknown>
}

export interface IssueReport {
  issue_report_id: string
  project_id: string
  created_at: string
  trace_date_range: { from: string; to: string }
  total_traces_analyzed: number
  issues: Issue[]
}

// ─── Optimization Run ─────────────────────────────────────────────────────────

export interface OptimizationFilters {
  languages: string[] | null
  content_types: string[] | null
  date_range: { from: string; to: string } | null
}

export interface IterationResult {
  iteration: number
  issue_report_id: string | null
  draft_id: string | null
  comparison_id: string | null
  status: string // complete|running|failed
  outcome: string | null // improved|plateau|regressed
}

export interface OptimizationRun {
  run_id: string
  project_id: string
  created_at: string
  status: string
  trigger: string
  triggered_by: string
  filters: OptimizationFilters | null
  max_iterations: number
  min_sample_size: number
  significance_threshold: number
  improvement_plateau_threshold: number
  iterations: IterationResult[] | null
  final_comparison_id: string | null
  pr_url: string | null
  completed_at: string | null
  error_message: string | null
}

// ─── Model Sweep ──────────────────────────────────────────────────────────────

export interface ModelSweep {
  sweep_id: string
  project_id: string
  created_at: string
  status: string // pending|running|complete|failed
  sample_size: number
  content_types: string[]
  languages: string[]
  baseline_model_id: string
  models: unknown[] // JSON array of per-model result objects
  recommendation: Record<string, unknown> | null
  completed_at: string | null
  error_message: string | null
}

export interface ModelSweepResult {
  model_id: string
  mean_score: number
  median_score: number
  pass_rate: number
  avg_cost_usd: number
  avg_latency_ms: number
  trace_count: number
}

// ─── Judge TDD ────────────────────────────────────────────────────────────────

export interface CodedFailureTrace {
  trace_id: string
  expected_dimension: string
  expected_max_score: number
  failure_description: string
}

export interface CodedPassingTrace {
  trace_id: string
  expected_min_score: number
  description: string
}

export interface JudgeTDDRun {
  tdd_run_id: string
  project_id: string
  created_at: string
  status: string // coding_traces|iterating_judge|validating|complete|failed
  triggered_by: string
  bug_description: string
  bug_category: string
  coded_failure_traces: CodedFailureTrace[]
  coded_passing_traces: CodedPassingTrace[]
  iterations: unknown[]
  max_iterations: number
  final_judge_version: string | null
  final_detection_rate: number | null
  final_false_positive_rate: number | null
  pr_url: string | null
  completed_at: string | null
  error_message: string | null
}

// ─── Metrics ──────────────────────────────────────────────────────────────────

export interface MetricAggregation {
  language: string | null
  content_type: string | null
  dimension: string | null
  mean: number
  median: number
  count: number
  distribution: Record<string, number>
}

// ─── Cost Metrics ─────────────────────────────────────────────────────────────

export interface CostAggregation {
  model_id: string
  step: string // translation|judge|sandbox_replay
  total_input_tokens: number
  total_output_tokens: number
  total_cost_usd: number
  avg_latency_ms: number
  p50_latency_ms: number
  p95_latency_ms: number
  call_count: number
}

// ─── Trace Explorer (composite) ───────────────────────────────────────────────

export interface TraceExploreItem extends Trace {
  judge_result: JudgeResult | null
  annotations: Annotation[]
  annotation_count: number
}
