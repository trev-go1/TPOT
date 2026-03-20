# Translation Prompt Optimization Tool (TPOT) — PRD

## Context

Go1's `translated-language-service` uses Claude on AWS Bedrock to translate e-learning content across five content types (text, VTT/SRT, JSON UI, PO, XLIFF) and 120+ target languages. The translation prompts — a shared system prompt plus format-specific user prompts — were developed and refined manually through a separate POC (`poc_translation_quality_assessor`). That POC proved two things: (a) an LLM-as-a-judge approach using a 9-dimension, 5-level rubric reliably identifies translation weaknesses, and (b) iterative prompt refinement driven by judge feedback produces measurable quality gains.

However, the current refinement process is entirely manual: a human runs comparisons, reads judge feedback, decides what to change, tests again, and eventually copies the improved prompt into the production repo via a pull request.

**Three problems this solves:**

1.  **No visibility into production quality.** No structured data on how translations perform in production by language, content type, or dimension.
2.  **Manual, slow iteration.** Prompt improvement takes days per iteration.
3.  **No safety net.** Prompt changes go from a laptop to a PR with no automated validation.

**This is a standalone tool** — not an extension of the existing POC. This PRD will be handed off to the team maintaining the `translated-language-service` for implementation. Design is **stack-agnostic**; infrastructure choices are left to the implementing team; **data contracts and interfaces** are specified.

**Generic by design.** While the initial implementation targets the translation pipeline, the core components (trace capture, judge-driven evaluation, prompt optimization, model sweeping) are designed to be **generic to any system/user/judge prompt combination**. A "project" abstraction separates traces by purpose (translation, content generation, classification) and environment (dev, QA, production), similar to Arize Phoenix's project model. The translation use case is the first project — not the only one the tool supports.

---

## 1\. Goals and Success Metrics

### Goals

1.  Capture structured traces from every production translation call.
2.  Run the 9-dimension quality judge against production translations (real-time or batch).
3.  Automatically identify systematic weaknesses by clustering low scores.
4.  Generate improved prompts using an LLM, targeting the specific weaknesses found.
5.  Validate improvements by replaying historical traces through new prompts in a sandbox using the same Bedrock model.
6.  Iterate automatically until improvements plateau or max iterations reached.
7.  Raise a PR to the `translated-language-service` repo with improved prompts and comparison evidence.
8.  Provide a web UI for PMs and a CLI for automated/CI use.
9.  Sweep across models (e.g., Sonnet 4.6 vs Haiku 4.5) to find the most cost-effective model that maintains quality thresholds while minimizing cost and maximizing speed.
10.  Support a TDD-style judge improvement workflow — when escaped bugs are found that the judge doesn't catch, iterate the judge prompt until it reliably detects the issue, then use the improved judge to optimize translation prompts.
11.  Provide a trace viewer with annotation capabilities — open coding (free-form comments) and axial coding (classification against predefined categories) on individual traces and judge results.
12.  Support multiple projects to separate traces by system (translation, classification, etc.) and environment (dev, QA, production), enabling the tool to be reused for any LLM operation beyond translation.

### Success Metrics

| Metric | Target |
| --- | --- |
| Mean score across all 9 dimensions (production baseline) | Establish baseline within 2 weeks of trace capture |
| Dimension scores after first automated optimization cycle | Statistically significant improvement (p \< 0.05) in at least 1 dimension |
| Time from issue detection to validated PR | \< 4 hours (unattended) vs. days (manual) |
| Percentage of production translations with traces captured | 100% |
| False positive rate of issue detection | \< 10% (issues not reproducible in sandbox) |
| Cost reduction via model sweep | Identify model that maintains quality ≥ 3.5 mean at ≥ 30% lower cost |
| Judge escaped bug detection rate | New judge version detects ≥ 95% of coded failure traces |

---

## 2\. User Stories

### PM via Web UI

| ID | Story | Acceptance Criteria |
| --- | --- | --- |
| US-1 | As a PM, I want to see a dashboard of production translation quality over time so I can identify trends and regressions. | Dashboard shows aggregated scores by language, content type, and dimension with time-series charts. |
| US-2 | As a PM, I want to drill down into specific languages or content types that are underperforming. | Drill-down shows individual traces with judge explanations for low scores. |
| US-3 | As a PM, I want to trigger an optimization run for a specific language/content-type combination. | Optimization run starts, progress is visible, results shown when complete. |
| US-4 | As a PM, I want to review before/after comparison data before it becomes a PR. | Side-by-side comparison shows per-dimension score changes with statistical significance indicators. |
| US-5 | As a PM, I want to see the iteration history of an optimization run. | Each iteration shows what was changed, why, and the resulting scores. |
| US-11 | As a PM, I want to run a model sweep to compare translation quality, cost, and speed across different Bedrock models. | Sweep results show per-model quality scores, cost per 1K tokens, latency, with a recommendation for the optimal model. |
| US-12 | As a PM, I want to flag an escaped bug — a translation problem the judge missed — and trigger a TDD-style judge improvement cycle. | I can tag traces with the issue, the system iterates the judge until it detects the issue, validates across coded traces, and raises a PR for the improved judge. |
| US-13 | As a PM, I want to see cost and speed metrics for every step (translation, judge, sandbox replay) broken down by model. | Dashboard shows cost/speed/token usage per model per step, enabling cost optimization decisions. |
| US-16 | As a PM, I want to browse traces with full input/output/judge results and add open-coded comments or classify them against predefined categories. | Trace viewer shows full detail. I can add free-text annotations (open coding) and apply category labels (axial coding) to any trace. |
| US-17 | As a PM, I want to create and switch between projects (e.g., "Translation - Production", "Translation - QA", "Content Classification") to keep traces organized. | Project selector in the UI. Each project has its own traces, judge results, and optimization runs. |
| US-18 | As a PM, I want to filter and search traces by annotation labels, judge scores, language, content type, or date range. | Trace explorer supports combined filters. Annotated traces are searchable by their codes/labels. |

### Engineer via CLI

| ID | Story | Acceptance Criteria |
| --- | --- | --- |
| US-6 | As an engineer, I want to run a fully automated optimization loop from the command line. | CLI runs end-to-end: detect issues, generate improvements, validate, raise PR. |
| US-7 | As an engineer, I want to filter optimization runs by language, content type, or date range. | CLI accepts `--language`, `--content-type`, `--since`, `--until` flags. |
| US-8 | As an engineer, I want to replay traces through a new prompt version to test manual changes. | CLI accepts a prompt file path and replays traces, outputting comparison results. |
| US-14 | As an engineer, I want to sweep models via CLI to find the cheapest model that meets quality thresholds. | CLI accepts `--models`, `--quality-floor`, outputs ranked model comparison with cost/speed/quality. |
| US-15 | As an engineer, I want to run a judge TDD cycle from CLI, providing coded failure traces as the test suite. | CLI accepts tagged traces, iterates judge, validates, and optionally raises a PR. |

### Automated Pipeline

| ID | Story | Acceptance Criteria |
| --- | --- | --- |
| US-9 | As the system, I want to run batch judge assessment nightly on the day's traces. | Scheduled job processes all unassessed traces from past 24 hours. |
| US-10 | As the system, I want to detect threshold breaches and auto-trigger optimization runs. | Threshold breach triggers optimization; run is logged and notifies via configured channel. |

---

## 3\. System Architecture

### Component Overview

Seven major components plus two interfaces (UI and CLI). All components communicate through well-defined data contracts.

```
                    ┌──────────────────────────────────────────────────┐
                    │          translated-language-service             │
                    │              (production)                        │
                    │                                                  │
                    │  ┌────────────────────────────────────────────┐  │
                    │  │  Trace Emitter (instrumentation layer)     │  │
                    │  │  Emits TranslationTrace on every call      │  │
                    │  └──────────────────┬─────────────────────────┘  │
                    └─────────────────────┼────────────────────────────┘
                                          │ TranslationTrace
                                          ▼
                    ┌──────────────────────────────────────────────────┐
                    │              Trace Store                         │
                    │  Stores all traces; queryable by language,       │
                    │  content_type, date, prompt_version, etc.        │
                    └──────┬─────────────────────────┬─────────────────┘
                           │                         │
              ┌────────────▼──────────┐    ┌─────────▼───────────────┐
              │   Production Judge    │    │    Sandbox Replayer     │
              │   Runs 9-dimension    │    │    Re-runs traces with  │
              │   assessment against  │    │    new prompts on same  │
              │   stored traces       │    │    Bedrock model        │
              └────────────┬──────────┘    └──────────┬──────────────┘
                           │                          │
                           ▼                          │
              ┌────────────────────────┐              │
              │   Issue Identifier     │              │
              │   Clusters low scores  │              │
              │   by language, content │              │
              │   type, dimension      │              │
              └────────────┬───────────┘              │
                           │                          │
                           ▼                          │
              ┌────────────────────────┐              │
              │  Prompt Improver       │◄─────────────┘
              │  LLM-driven prompt     │    (sandbox results feed
              │  modification          │     back for iteration)
              └────────────┬───────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  Comparative Assessor  │
              │  Runs judge on sandbox │
              │  translations; compares│
              │  to production scores  │
              └────────────┬───────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │   PR Generator         │
              │   Creates branch,      │
              │   writes prompt files, │
              │   opens PR with        │
              │   evidence             │
              └────────────────────────┘
                           │
              ┌────────────┴───────────────┐
              │                            │
         ┌────▼────┐              ┌────────▼──────┐
         │  Web UI │              │     CLI       │
         │  (PM)   │              │  (Engineer /  │
         │         │              │   CI/CD)      │
         └─────────┘              └───────────────┘
```

### Component Responsibilities

| Component | Input | Output | Responsibility |
| --- | --- | --- | --- |
| **Trace Emitter** | Production call data | `TranslationTrace` | Instruments production service to emit structured trace data after every call. \< 5ms added latency. Fire-and-forget with local buffering and retry. |
| **Trace Store** | `TranslationTrace` records | Query results | Persists traces. Queryable by language, content\_type, date range, prompt\_version, lo\_id. Min 90-day retention. |
| **Production Judge** | `TranslationTrace` | `JudgeResult` | Runs 9-dimension assessment prompt against source/translation pairs. Batch mode with sampling recommended to start. |
| **Issue Identifier** | Set of `JudgeResult` records | `IssueReport` | Aggregates judge results, clusters low scores, identifies systematic patterns, ranks by frequency × severity. |
| **Prompt Improver** | Current prompt(s) + `IssueReport` | `PromptDraft` | Uses LLM to generate improved prompts targeting identified issues. Supports monolithic and composable architectures. |
| **Sandbox Replayer** | `TranslationTrace[]` + `PromptDraft` | `SandboxTrace[]` | Re-runs historical traces through new prompt on same Bedrock model. Everything except prompt is held constant. |
| **Comparative Assessor** | Production + sandbox `JudgeResult[]` | `ComparisonReport` | Runs judge on sandbox translations, computes deltas, performs statistical significance tests. |
| **Model Sweeper** | `TranslationTrace[]` + model list | `ModelSweepReport` | Replays the same traces across multiple Bedrock models, judges each, and ranks by quality/cost/speed trade-off. |
| **Judge Improver** | Coded failure traces + current judge prompt | `JudgeDraft` | TDD-style judge prompt iteration — evolves the assessment prompt until it reliably detects escaped bugs, validated against a coded test suite. |
| **PR Generator** | `PromptDraft` or `JudgeDraft` + `ComparisonReport` | GitHub PR | Creates branch, writes prompt files, opens PR with comparison evidence. |

---

## 3a. Generic Architecture and Projects

### Design Principle: Generic First, Translation-Specific Second

While the initial implementation targets Go1's translation pipeline, the tool's core abstractions are **generic to any single-turn LLM operation** that follows the pattern:

```
Input → System/User Prompt → LLM → Output → Judge Prompt → Scores
```

This covers translation, content classification, summarization, extraction, or any other LLM-powered operation. The translation-specific elements (content types, language dimensions, format-specific prompts) are **project-level configuration**, not hard-coded into the core.

### Project Model

Inspired by Arize Phoenix's project concept, a **Project** is the top-level container that scopes all data and configuration.

```
┌─────────────────────────────────────────────────────────────────┐
│                        TPOT Instance                            │
│                                                                 │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐  │
│  │  Project:         │  │  Project:         │  │  Project:     │  │
│  │  Translation      │  │  Translation      │  │  Content      │  │
│  │  (Production)     │  │  (QA)             │  │  Classifier   │  │
│  │                   │  │                   │  │               │  │
│  │  • Traces         │  │  • Traces         │  │  • Traces     │  │
│  │  • Judge results  │  │  • Judge results  │  │  • Judge      │  │
│  │  • Annotations    │  │  • Annotations    │  │  • Annotations│  │
│  │  • Opt runs       │  │  • Opt runs       │  │  • Opt runs   │  │
│  │  • Sweeps         │  │  • Sweeps         │  │  • Sweeps     │  │
│  │                   │  │                   │  │               │  │
│  │  Config:          │  │  Config:          │  │  Config:      │  │
│  │  • Judge prompt   │  │  • Judge prompt   │  │  • Judge      │  │
│  │  • Dimensions     │  │  • Dimensions     │  │  • Dimensions │  │
│  │  • Score range    │  │  • Score range    │  │  • Score range│  │
│  │  • Quality floor  │  │  • Quality floor  │  │  • Quality    │  │
│  │  • Model config   │  │  • Model config   │  │  • Model      │  │
│  └──────────────────┘  └──────────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### What's Generic vs What's Project-Specific

| Layer | Generic (core) | Project-specific (config) |
| --- | --- | --- |
| **Trace capture** | Span model, OpenInference attributes, cost/speed tracking | Content type taxonomy, metadata fields |
| **Judge** | Score parsing, result storage, batch runner | Judge prompt, dimension names, score range, NA handling |
| **Issue identification** | Clustering algorithm, severity/frequency ranking | Grouping dimensions (language, content\_type are translation-specific) |
| **Prompt improvement** | Meta-prompt construction, guard rails framework, iteration loop | Specific guard rails (compliance rules are translation-specific) |
| **Sandbox replay** | Trace replay engine, same-model constraint | Prompt assembly (composable modules are translation-specific) |
| **Comparative assessor** | Wilcoxon test, Bonferroni correction, regression detection | Dimension names, quality floor values |
| **Model sweep** | Multi-model replay, cost/quality ranking | Quality floor per dimension |
| **Annotations** | Open coding, axial coding framework | Code categories and label taxonomies |

### Trace Model — OpenInference Alignment

Following industry standards from Arize Phoenix and OpenTelemetry GenAI semantic conventions, the trace model uses a **hierarchical span structure**:

```
Trace (one end-to-end operation)
├── Span: CHAIN (overall pipeline)
│   ├── Span: PROMPT (system prompt assembly)
│   ├── Span: LLM (translation/generation call)
│   │   Attributes: model_id, input_tokens, output_tokens, latency, cost
│   └── Span: EVALUATOR (judge call)
│       Attributes: judge_model_id, judge_tokens, judge_latency, judge_cost
└── Annotations[] (human feedback, codes, classifications)
```

**OpenInference-aligned attribute naming** (used in our trace schema):

| Our attribute | OpenInference equivalent | Purpose |
| --- | --- | --- |
| `model_id` | `llm.model_name` | Which model was called |
| `input_token_count` | `llm.token_count.prompt` | Input tokens |
| `output_token_count` | `llm.token_count.completion` | Output tokens |
| `cost_usd` | `llm.cost.total` | Cost in USD |
| `latency_ms` | Span duration | Time to complete |
| `system_prompt_version` | `llm.prompt_template.version` | Prompt version |
| `system_prompt_hash` | `llm.prompt_template.template` (hash) | Exact prompt content |

This alignment means traces can optionally be forwarded to Phoenix or any OpenTelemetry-compatible backend for visualization, without changing the data model.

### Annotation Model

Annotations are first-class entities attached to traces. Two types:

**Open Coding** (qualitative, exploratory):

*   Free-form comments on any trace or judge result
*   Used during early investigation — "What patterns am I seeing?"
*   No predefined categories — the analyst discovers themes from the data

**Axial Coding** (structured, categorical):

*   Apply predefined labels/categories to traces
*   Used after themes emerge — systematically classify traces against a taxonomy
*   Categories are project-specific (e.g., for translation: "dialect\_error", "glossary\_violation", "format\_corruption", "false\_positive\_judge")
*   Multiple labels per trace (multi-select)
*   Feeds directly into the Issue Identifier — coded traces provide ground truth for issue clustering

This mirrors LangSmith's annotation queue pattern but keeps it lightweight — no reviewer assignment or conflict prevention, just structured tagging.

### Unified Data Model Principle

Following Braintrust's key design insight: **production traces and evaluation experiments use the same data structure.** A trace from a production translation is structurally identical to a trace from a sandbox replay or model sweep. This means:

*   Production traces can seamlessly become test datasets
*   The same judge/scorer works in both contexts
*   No separate schemas for "logs" vs "experiments"
*   Filtering by `source` (production, sandbox, sweep) distinguishes context

---

## 4\. Data Models / Schemas

### 4.0 Project

Top-level container scoping all data. Every trace, judge result, annotation, and run belongs to exactly one project.

```
{
  "project_id": "uuid-v4",
  "name": "Translation - Production",
  "slug": "translation-production",           // URL-safe identifier
  "description": "Production translation pipeline traces from translated-language-service",
  "created_at": "2026-03-19T10:00:00Z",

  // Environment tagging
  "environment": "production|qa|development|sandbox",

  // What system this project traces
  "system": {
    "name": "translated-language-service",
    "repo_url": "https://github.com/CoorpAcademy/translated-language-service",
    "operation_type": "translation"           // translation|classification|generation|extraction|custom
  },

  // Project-specific configuration
  "config": {
    // Judge configuration
    "judge_prompt_path": "prompts/assessment_prompt_v22.md",
    "judge_model_id": "anthropic.claude-sonnet-4-6-20250514-v1:0",
    "dimensions": [
      "translation_coverage", "accuracy_meaning", "compliance_legal_integrity",
      "dialect_consistency", "grammar", "sentence_flow_clarity",
      "consistency_across_translation", "cultural_relevance", "tone_formality"
    ],
    "score_range": {"min": 1, "max": 5, "na_allowed": true},
    "quality_floor": 3.5,

    // Trace grouping dimensions (project-specific — translation uses language/content_type)
    "grouping_dimensions": ["target_language", "content_type"],

    // Annotation taxonomy for axial coding
    "annotation_categories": [
      {"key": "dialect_error", "label": "Dialect Error", "color": "#e74c3c"},
      {"key": "glossary_violation", "label": "Glossary Violation", "color": "#e67e22"},
      {"key": "format_corruption", "label": "Format Corruption", "color": "#9b59b6"},
      {"key": "false_positive_judge", "label": "Judge False Positive", "color": "#3498db"},
      {"key": "false_negative_judge", "label": "Judge False Negative", "color": "#2ecc71"},
      {"key": "compliance_issue", "label": "Compliance Issue", "color": "#e74c3c"},
      {"key": "tone_mismatch", "label": "Tone Mismatch", "color": "#f39c12"}
    ],

    // Model pricing (for cost calculations)
    "model_pricing": {
      "anthropic.claude-sonnet-4-6-20250514-v1:0": {"input_per_1k": 0.003, "output_per_1k": 0.015},
      "anthropic.claude-haiku-4-5-20251001-v1:0": {"input_per_1k": 0.0008, "output_per_1k": 0.004}
    },

    // Target repo for PR generation
    "target_repo": "CoorpAcademy/translated-language-service",
    "prompt_directory": "prompts/"
  }
}
```

### 4.0a Annotation

First-class entity attached to any trace or judge result. Supports both open coding (exploratory) and axial coding (categorical).

```
{
  "annotation_id": "uuid-v4",
  "project_id": "string",                    // FK to Project
  "trace_id": "string",                      // FK to TranslationTrace
  "judge_result_id": "string|null",          // FK to JudgeResult (if annotating a specific judgment)
  "created_at": "2026-03-19T11:00:00Z",
  "updated_at": "2026-03-19T11:05:00Z",
  "annotator": "trevor.devroome",

  // Open coding (free-form)
  "comment": "This translation uses metropolitan French vocabulary throughout despite fr-ca target. The judge scored dialect_consistency=3 but should be 1-2 given the systematic use of anglicisms.",

  // Axial coding (categorical)
  "labels": ["dialect_error", "false_positive_judge"],

  // Optional structured scoring (for human calibration against judge)
  "human_scores": {
    "dialect_consistency": {"score": 1, "why": "Systematic use of fr-fr vocabulary in fr-ca target"}
  },

  // Linking to judge TDD (annotation can become a coded trace for TDD)
  "tdd_run_id": "string|null",
  "tdd_trace_type": "failure|passing|null"
}
```

### 4.1 TranslationTrace

One trace per translation call — the atomic unit of data.

```
{
  // Identity
  "trace_id": "uuid-v4",
  "project_id": "string",                  // FK to Project — scopes this trace
  "timestamp": "2026-03-19T10:30:00Z",
  "request_id": "string",                  // Production service request ID
  "source": "production|sandbox|sweep",    // Where this trace originated

  // Input
  "source_text": "string",
  "source_language": "en",              // ISO 639-1 + optional ISO 3166-1
  "target_language": "fr-ca",
  "content_type": "text|vtt|json_ui|po|xliff",

  // Prompt versioning
  "system_prompt_version": "v8",
  "user_prompt_version": "v9",          // Format-specific
  "system_prompt_hash": "sha256",       // Content hash for exact reproducibility
  "user_prompt_hash": "sha256",

  // Model
  "model_id": "anthropic.claude-3-5-sonnet-20241022-v2:0",
  "model_parameters": {
    "max_tokens": 4096,
    "temperature": 0,
    "top_p": 1
  },

  // Output
  "translated_text": "string",

  // Metadata
  "content_provider": "string|null",
  "lo_id": "string|null",
  "input_token_count": 1234,
  "output_token_count": 567,
  "latency_ms": 2345,
  "cost_usd": 0.0085,                 // Estimated cost of this translation call

  // Composable prompt metadata (Phase 7)
  "prompt_modules": [
    {"module_type": "glossary", "module_id": "fr-ca-glossary-v2", "module_hash": "sha256"},
    {"module_type": "language_rules", "module_id": "fr-ca-rules-v1", "module_hash": "sha256"}
  ]
}
```

### 4.2 JudgeResult

One per trace. Maps 1:1 with a TranslationTrace.

```
{
  "judge_result_id": "uuid-v4",
  "trace_id": "string",                 // FK to TranslationTrace
  "timestamp": "2026-03-19T10:31:00Z",
  "assessment_prompt_version": "v22",
  "assessment_prompt_hash": "sha256",
  "judge_model_id": "string",

  // Judge execution metrics (tracked separately from translation metrics)
  "judge_input_token_count": 2048,
  "judge_output_token_count": 512,
  "judge_latency_ms": 1850,
  "judge_cost_usd": 0.0042,           // Estimated cost of this judge call

  "scores": {
    "translation_coverage":           {"score": 4, "label": "Good", "why": "string"},
    "accuracy_meaning":               {"score": 5, "label": "Excellent", "why": "string"},
    "compliance_legal_integrity":     {"score": "NA", "label": "NA", "why": "No compliance content"},
    "dialect_consistency":            {"score": 3, "label": "Acceptable", "why": "string"},
    "grammar":                        {"score": 4, "label": "Good", "why": "string"},
    "sentence_flow_clarity":          {"score": 4, "label": "Good", "why": "string"},
    "consistency_across_translation": {"score": 5, "label": "Excellent", "why": "string"},
    "cultural_relevance":             {"score": 3, "label": "Acceptable", "why": "string"},
    "tone_formality":                 {"score": 4, "label": "Good", "why": "string"}
  },

  // Derived
  "overall_numeric_score": 4.0,         // Average of non-NA scores
  "pass": true,                         // All applicable dimensions >= 3
  "failing_dimensions": [],

  // Denormalized for query efficiency
  "source_language": "en",
  "target_language": "fr-ca",
  "content_type": "text",
  "system_prompt_version": "v8",
  "user_prompt_version": "v9"
}
```

### 4.3 IssueReport

Output of Issue Identifier — a cluster of related quality problems.

```
{
  "issue_report_id": "uuid-v4",
  "created_at": "2026-03-19T12:00:00Z",
  "trace_date_range": {"from": "2026-03-12T00:00:00Z", "to": "2026-03-19T00:00:00Z"},
  "total_traces_analyzed": 5000,

  "issues": [
    {
      "issue_id": "uuid-v4",
      "severity": "high|medium|low",
      "frequency": 0.23,                // Fraction of traces exhibiting this issue
      "dimension": "dialect_consistency",
      "affected_languages": ["fr-ca", "pt-br"],
      "affected_content_types": ["text", "vtt"],
      "description": "French Canadian translations frequently use Metropolitan French vocabulary.",
      "representative_examples": [
        {
          "trace_id": "string",
          "source_snippet": "string",
          "translated_snippet": "string",
          "judge_score": 2,
          "judge_why": "Uses 'le meeting' (fr-fr) instead of 'la réunion' (fr-ca standard)."
        }
        // up to 5 examples
      ],
      "suggested_prompt_area": "system_prompt|user_prompt|glossary|language_rules",
      "current_prompt_version": {"system": "v8", "user": "v9"}
    }
  ]
}
```

### 4.4 PromptDraft

Output of Prompt Improver.

```
{
  "draft_id": "uuid-v4",
  "created_at": "2026-03-19T12:05:00Z",
  "iteration": 1,
  "optimization_run_id": "uuid-v4",
  "issue_report_id": "uuid-v4",

  "prompt_type": "system_prompt|user_prompt|glossary|language_rules",
  "content_type": "text|vtt|json_ui|po|xliff|all",
  "base_version": "v8",
  "draft_content": "string",             // Full prompt text

  "changes_made": [
    {
      "section": "Dialect & Locale Reference > French Variants",
      "change_type": "addition|modification|removal",
      "description": "Added explicit instruction to avoid anglicisms for fr-ca.",
      "addresses_issues": ["issue-uuid-1"]
    }
  ],

  "rationale": "string"
}
```

### 4.5 SandboxTrace

Re-translation of a historical trace using a new prompt.

```
{
  "sandbox_trace_id": "uuid-v4",
  "original_trace_id": "string",
  "optimization_run_id": "string",
  "draft_id": "string",
  "timestamp": "2026-03-19T12:10:00Z",

  "source_text": "string",
  "source_language": "en",
  "target_language": "fr-ca",
  "content_type": "text",

  "translated_text": "string",

  "model_id": "string",
  "model_parameters": {},
  "input_token_count": 1234,
  "output_token_count": 567,
  "latency_ms": 2345,
  "cost_usd": 0.0085                  // Estimated cost of this translation call
}
```

### 4.6 ComparisonReport

Output of Comparative Assessor.

```
{
  "comparison_id": "uuid-v4",
  "optimization_run_id": "string",
  "iteration": 1,
  "sample_size": 200,
  "production_prompt": {"system": "v8", "user": "v9"},
  "candidate_prompt": {"draft_id": "string"},

  "overall": {
    "production_mean": 3.82,
    "candidate_mean": 4.15,
    "delta": 0.33,
    "p_value": 0.003,
    "significant": true,
    "effect_size": 0.45,               // Cohen's d
    "winner": "candidate"
  },

  "by_dimension": {
    "dialect_consistency": {
      "production_mean": 2.8,
      "candidate_mean": 3.9,
      "delta": 1.1,
      "p_value": 0.001,
      "significant": true,
      "sample_size": 200
    }
    // ... all 9 dimensions
  },

  "by_language": {
    "fr-ca": {
      "production_mean": 3.4,
      "candidate_mean": 4.2,
      "delta": 0.8,
      "sample_size": 50
    }
  },

  "by_content_type": {
    "text": { /* same structure */ },
    "vtt": { /* same structure */ }
  },

  "regressions": [
    {
      "dimension": "tone_formality",
      "production_mean": 4.2,
      "candidate_mean": 3.9,
      "delta": -0.3,
      "p_value": 0.08,
      "significant": false
    }
  ]
}
```

### 4.7 OptimizationRun

Top-level entity tracking the full lifecycle.

```
{
  "run_id": "uuid-v4",
  "created_at": "2026-03-19T12:00:00Z",
  "status": "pending|analyzing|improving|replaying|comparing|complete|failed",
  "trigger": "manual|scheduled|threshold_breach",
  "triggered_by": "trevor.devroome|system",

  "filters": {
    "languages": ["fr-ca", "pt-br"],        // null = all
    "content_types": ["text"],               // null = all
    "date_range": {"from": "...", "to": "..."}
  },

  "max_iterations": 5,
  "min_sample_size": 100,
  "significance_threshold": 0.05,
  "improvement_plateau_threshold": 0.05,

  "iterations": [
    {
      "iteration": 1,
      "issue_report_id": "string",
      "draft_id": "string",
      "comparison_id": "string",
      "status": "complete",
      "outcome": "improved|plateau|regressed"
    }
  ],

  "final_comparison_id": "string|null",
  "pr_url": "string|null",
  "completed_at": "2026-03-19T14:00:00Z|null"
}
```

### 4.8 ModelSweepReport

Output of the Model Sweeper — compares quality/cost/speed across models.

```
{
  "sweep_id": "uuid-v4",
  "created_at": "2026-03-19T14:00:00Z",
  "sample_size": 100,
  "content_types": ["text", "vtt"],
  "languages": ["fr-ca", "de-de", "ja"],
  "baseline_model_id": "anthropic.claude-sonnet-4-6-20250514-v1:0",

  "models": [
    {
      "model_id": "anthropic.claude-sonnet-4-6-20250514-v1:0",
      "display_name": "Sonnet 4.6",

      // Quality
      "overall_mean_score": 4.15,
      "by_dimension": {
        "translation_coverage": {"mean": 4.3, "p_value_vs_baseline": null},
        "accuracy_meaning": {"mean": 4.5, "p_value_vs_baseline": null}
        // ... all 9 dimensions
      },
      "pass_rate": 0.92,                // % of traces with all dimensions >= 3

      // Cost
      "total_input_tokens": 512000,
      "total_output_tokens": 256000,
      "cost_per_1k_input_tokens": 0.003,
      "cost_per_1k_output_tokens": 0.015,
      "total_translation_cost_usd": 5.38,
      "total_judge_cost_usd": 2.14,     // Judge cost tracked separately
      "avg_cost_per_trace_usd": 0.054,

      // Speed
      "avg_translation_latency_ms": 2345,
      "p50_latency_ms": 2100,
      "p95_latency_ms": 4200,
      "avg_judge_latency_ms": 1850,     // Judge latency tracked separately

      // Verdict
      "meets_quality_floor": true,
      "quality_delta_vs_baseline": 0.0,
      "cost_delta_vs_baseline_pct": 0.0,
      "speed_delta_vs_baseline_pct": 0.0
    },
    {
      "model_id": "anthropic.claude-haiku-4-5-20251001-v1:0",
      "display_name": "Haiku 4.5",

      "overall_mean_score": 3.72,
      "by_dimension": {
        "translation_coverage": {"mean": 4.1, "p_value_vs_baseline": 0.12},
        "accuracy_meaning": {"mean": 3.8, "p_value_vs_baseline": 0.003}
      },
      "pass_rate": 0.78,

      "total_input_tokens": 512000,
      "total_output_tokens": 248000,
      "cost_per_1k_input_tokens": 0.0008,
      "cost_per_1k_output_tokens": 0.004,
      "total_translation_cost_usd": 1.40,
      "total_judge_cost_usd": 2.14,     // Same judge model/cost
      "avg_cost_per_trace_usd": 0.014,

      "avg_translation_latency_ms": 980,
      "p50_latency_ms": 850,
      "p95_latency_ms": 1800,
      "avg_judge_latency_ms": 1850,

      "meets_quality_floor": true,       // If quality_floor = 3.5
      "quality_delta_vs_baseline": -0.43,
      "cost_delta_vs_baseline_pct": -74.0,
      "speed_delta_vs_baseline_pct": -58.2
    }
  ],

  // Recommendation
  "recommendation": {
    "optimal_model_id": "anthropic.claude-haiku-4-5-20251001-v1:0",
    "rationale": "Haiku 4.5 meets quality floor (3.72 >= 3.5) at 74% lower cost and 58% lower latency. Two dimensions (accuracy_meaning, dialect_consistency) show statistically significant but acceptable degradation.",
    "caveats": ["accuracy_meaning drops from 4.5 to 3.8 — monitor compliance-heavy content separately"]
  }
}
```

### 4.9 JudgeTDDRun

Top-level entity for the TDD-style judge improvement workflow.

```
{
  "tdd_run_id": "uuid-v4",
  "created_at": "2026-03-19T15:00:00Z",
  "status": "coding_traces|iterating_judge|validating|complete|failed",
  "triggered_by": "trevor.devroome",

  // The escaped bug being addressed
  "bug_description": "Judge does not detect when Japanese honorific levels are mismatched between source and translation",
  "bug_category": "language_specific_rules|dimension_gap|scoring_criteria|new_dimension",

  // Coded test suite — traces manually tagged as exhibiting the bug
  "coded_failure_traces": [
    {
      "trace_id": "uuid",
      "expected_dimension": "dialect_consistency",   // Which dimension should catch this
      "expected_max_score": 2,                       // Judge should score <= this
      "failure_description": "Uses casual 'です/ます' form when source uses formal '御座います' register"
    }
    // Minimum 5 coded traces for statistical validity
  ],
  "coded_passing_traces": [
    {
      "trace_id": "uuid",
      "expected_min_score": 4,                       // Judge should still score >= this
      "description": "Correctly translated honorific levels"
    }
    // Control traces to prevent over-fitting the judge
  ],

  // Iterations
  "iterations": [
    {
      "iteration": 1,
      "judge_draft_id": "uuid",
      "base_judge_version": "v22",

      // Results against coded failure traces
      "failure_detection_rate": 0.60,    // 3/5 failures correctly detected
      "false_negative_traces": ["uuid-1", "uuid-2"],

      // Results against coded passing traces (regression check)
      "false_positive_rate": 0.0,        // No passing traces incorrectly flagged

      // Results against broader trace corpus (generalization check)
      "broader_validation": {
        "sample_size": 100,
        "new_detections": 12,            // Previously-undetected issues found
        "score_distribution_shift": {
          "dimension": "dialect_consistency",
          "before_mean": 3.8,
          "after_mean": 3.4,
          "delta": -0.4
        }
      },

      "outcome": "insufficient|validated|regressed"
    }
  ],

  // Final result
  "final_judge_version": "v23",
  "final_detection_rate": 1.0,           // 5/5 coded failures detected
  "final_false_positive_rate": 0.0,
  "pr_url": "string|null",
  "completed_at": "2026-03-19T17:00:00Z|null"
}
```

---

## 5\. API Contracts

All APIs are REST/JSON. Authentication mechanism left to implementing team. All data-scoped endpoints require a `project_id` (via path parameter or header).

### 5.0 Projects

```
POST /api/v1/projects
{ "name": "Translation - Production", "environment": "production", "system": {...}, "config": {...} }
→ 201 Created { "project_id": "uuid" }

GET /api/v1/projects
→ 200 OK { "projects": [...] }

GET /api/v1/projects/{project_id}
→ 200 OK (Project schema)

PATCH /api/v1/projects/{project_id}
{ "config": { "annotation_categories": [...] } }
→ 200 OK
```

### 5.0a Annotations

```
POST /api/v1/projects/{project_id}/annotations
{
  "trace_id": "uuid",
  "comment": "Free-form observation about this trace",
  "labels": ["dialect_error", "false_positive_judge"],
  "human_scores": { "dialect_consistency": {"score": 1, "why": "..."} }
}
→ 201 Created { "annotation_id": "uuid" }

GET /api/v1/projects/{project_id}/annotations?trace_id=uuid&label=dialect_error&annotator=trevor
→ 200 OK { "total": 34, "annotations": [...] }

PATCH /api/v1/projects/{project_id}/annotations/{annotation_id}
{ "labels": ["dialect_error", "glossary_violation"], "comment": "Updated observation" }
→ 200 OK

DELETE /api/v1/projects/{project_id}/annotations/{annotation_id}
→ 204 No Content
```

### 5.0b Trace Explorer (search and filter)

```
GET /api/v1/projects/{project_id}/traces/explore?language=fr-ca&content_type=text&min_score=1&max_score=3&label=dialect_error&has_annotations=true&source=production&since=2026-03-12&limit=50
→ 200 OK {
  "total": 234,
  "traces": [
    {
      ...TranslationTrace,
      "judge_result": {...JudgeResult},           // Inline for viewer convenience
      "annotations": [...Annotation],             // All annotations on this trace
      "annotation_count": 3
    }
  ]
}
```

### 5.1 Trace Ingestion

```
POST /api/v1/traces
Body: TranslationTrace
→ 201 Created { "trace_id": "uuid" }
```

### 5.2 Trace Query

```
GET /api/v1/traces?language=fr-ca&content_type=text&since=2026-03-12&until=2026-03-19&limit=100&offset=0
→ 200 OK { "total": 5432, "traces": [...] }
```

### 5.3 Judge — Batch Assessment

```
POST /api/v1/judge/batch
{ "trace_ids": [...], "assessment_prompt_version": "v22" }
→ 202 Accepted { "job_id": "uuid", "status_url": "/api/v1/jobs/{job_id}" }
```

### 5.4 Judge Results Query

```
GET /api/v1/judge-results?language=fr-ca&dimension=dialect_consistency&min_score=1&max_score=3&limit=100
→ 200 OK { "total": 234, "results": [...] }
```

### 5.5 Aggregated Quality Metrics

```
GET /api/v1/metrics?group_by=language,dimension&since=2026-03-01
→ 200 OK { "aggregations": [{ "language": "fr-ca", "dimension": "dialect_consistency", "mean": 3.2, "median": 3, "count": 450, "distribution": {"1": 12, "2": 45, "3": 180, "4": 150, "5": 63} }] }
```

### 5.6 Optimization Run — Create

```
POST /api/v1/optimization-runs
{ "filters": { "languages": ["fr-ca"], "content_types": ["text", "vtt"], "date_range": {...} }, "max_iterations": 5, "auto_pr": true }
→ 202 Accepted { "run_id": "uuid", "status_url": "/api/v1/optimization-runs/{run_id}" }
```

### 5.7 Optimization Run — Status

```
GET /api/v1/optimization-runs/{run_id}
→ 200 OK (OptimizationRun schema)
```

### 5.8 Optimization Run — Approve/Reject (UI mode)

```
POST /api/v1/optimization-runs/{run_id}/approve
POST /api/v1/optimization-runs/{run_id}/reject
```

### 5.9 Prompt Versions

```
GET /api/v1/prompts?type=system_prompt
GET /api/v1/prompts/{prompt_id}
GET /api/v1/prompts/{prompt_id}/content
```

### 5.10 Model Sweep — Create

```
POST /api/v1/model-sweeps
{
  "models": [
    "anthropic.claude-sonnet-4-6-20250514-v1:0",
    "anthropic.claude-haiku-4-5-20251001-v1:0"
  ],
  "filters": { "languages": ["fr-ca", "de-de"], "content_types": ["text"] },
  "sample_size": 100,
  "quality_floor": 3.5,
  "judge_model_id": "anthropic.claude-sonnet-4-6-20250514-v1:0"  // Judge model is independent
}
→ 202 Accepted { "sweep_id": "uuid", "status_url": "/api/v1/model-sweeps/{sweep_id}" }
```

### 5.11 Model Sweep — Status/Results

```
GET /api/v1/model-sweeps/{sweep_id}
→ 200 OK (ModelSweepReport schema)
```

### 5.12 Judge TDD — Create

```
POST /api/v1/judge-tdd
{
  "bug_description": "Judge does not detect Japanese honorific mismatches",
  "bug_category": "language_specific_rules",
  "coded_failure_traces": [
    {"trace_id": "uuid", "expected_dimension": "dialect_consistency", "expected_max_score": 2, "failure_description": "..."}
  ],
  "coded_passing_traces": [
    {"trace_id": "uuid", "expected_min_score": 4, "description": "..."}
  ],
  "max_iterations": 5,
  "auto_pr": false
}
→ 202 Accepted { "tdd_run_id": "uuid", "status_url": "/api/v1/judge-tdd/{tdd_run_id}" }
```

### 5.13 Judge TDD — Status

```
GET /api/v1/judge-tdd/{tdd_run_id}
→ 200 OK (JudgeTDDRun schema)
```

### 5.14 Judge TDD — Code Trace (tag a trace as exhibiting a bug)

```
POST /api/v1/traces/{trace_id}/code
{
  "tdd_run_id": "uuid",
  "type": "failure|passing",
  "expected_dimension": "dialect_consistency",
  "expected_score_bound": 2,
  "description": "Uses casual register when source uses formal"
}
→ 201 Created
```

### 5.15 Cost/Speed Metrics

```
GET /api/v1/cost-metrics?group_by=model_id,step&since=2026-03-01
→ 200 OK {
  "aggregations": [
    {
      "model_id": "anthropic.claude-sonnet-4-6-20250514-v1:0",
      "step": "translation|judge|sandbox_replay",
      "total_input_tokens": 5120000,
      "total_output_tokens": 2560000,
      "total_cost_usd": 53.80,
      "avg_latency_ms": 2345,
      "p50_latency_ms": 2100,
      "p95_latency_ms": 4200,
      "call_count": 10000
    }
  ]
}
```

---

## 6\. Key Workflows

### 6.1 Trace Capture Flow

```
1. Client sends translation request to translated-language-service
2. Service processes translation via Claude on Bedrock
3. Service returns translation response to client
4. [Async] Trace Emitter serializes TranslationTrace
5. [Async] Trace emitted to Trace Store (fire-and-forget)
6. Trace Store persists
```

### 6.2 Batch Judge Flow

```
1. Scheduled trigger (cron) fires
2. Query Trace Store for all unassessed traces from past period
3. For each trace (with rate limiting):
   a. Construct assessment prompt from template + trace data
   b. Call Claude on Bedrock
   c. Parse response into JudgeResult
   d. Store JudgeResult
4. Update metrics aggregations
```

### 6.3 Full Optimization Loop

```
1. TRIGGER: Manual (UI/CLI) or automatic (threshold breach)
2. ANALYZE:
   a. Query JudgeResults matching scope filters
   b. Run Issue Identifier → IssueReport
   c. If no significant issues → exit, report "no action needed"
3. ITERATE (up to max_iterations):
   a. IMPROVE: Prompt Improver generates PromptDraft from IssueReport
   b. REPLAY: Sandbox Replayer re-translates sample traces with new prompt
   c. ASSESS: Comparative Assessor judges sandbox translations and compares
   d. DECIDE:
      - Improved + delta > plateau_threshold → continue to next iteration
      - Improved + delta < plateau_threshold → stop, use best draft
      - Regressed → discard draft, try alternative approach (or stop)
      - Plateau → stop, use best draft
4. SELECT best draft across all iterations
5. GENERATE PR with best draft and comparison evidence
6. NOTIFY via configured channel
```

### 6.4 Model Sweep Flow

```
1. TRIGGER: Manual (UI/CLI)
2. CONFIGURE:
   a. Select models to compare (e.g., Sonnet 4.6, Haiku 4.5)
   b. Set quality floor (minimum acceptable mean score, e.g., 3.5)
   c. Select judge model (independent of translation models — can be fixed)
   d. Select trace sample (stratified by language/content_type)
3. FOR EACH MODEL:
   a. Replay sample traces through this model (same prompt, different model)
   b. Record per-trace: translated_text, input_tokens, output_tokens, latency_ms, cost_usd
   c. Run judge against each translation (using the fixed judge model)
   d. Record per-judge-call: input_tokens, output_tokens, latency_ms, cost_usd
   e. Compute quality scores, pass rate, cost aggregates, latency percentiles
4. COMPARE:
   a. Rank models by quality (mean score, pass rate)
   b. For each model meeting quality floor, compute cost savings vs baseline
   c. Statistical test: per-dimension scores vs baseline model
   d. Flag any dimensions with statistically significant degradation
5. RECOMMEND:
   a. Identify optimal model (meets quality floor, lowest cost)
   b. Surface trade-offs and caveats
6. PRESENT results in UI or CLI output
```

### 6.5 Judge TDD Flow (Escaped Bug Resolution)

```
1. DISCOVER: PM or engineer identifies a translation problem the judge missed
2. CODE TRACES:
   a. Find traces exhibiting the escaped bug → tag as "coded failure traces"
      (minimum 5 for statistical validity)
   b. Find traces where the same aspect is handled correctly → tag as
      "coded passing traces" (control set to prevent over-fitting)
3. ITERATE JUDGE (up to max_iterations):
   a. ANALYZE: Feed the current judge prompt + coded failure traces to the
      Prompt Improver (in judge-improvement mode)
      - Show the judge's current scores on failure traces
      - Show what the judge SHOULD have scored
      - Show the specific failure pattern to detect
   b. GENERATE: Improver produces a new judge prompt draft targeting the gap
      - May add new scoring criteria to existing dimension
      - May add language-specific detection rules
      - May add a new sub-dimension
   c. TEST AGAINST CODED FAILURES:
      - Run new judge draft against all coded failure traces
      - Check: does the judge now score each trace ≤ expected_max_score?
      - Compute detection rate (e.g., 4/5 = 80%)
   d. TEST AGAINST CODED PASSING TRACES (regression check):
      - Run new judge draft against all coded passing traces
      - Check: does the judge still score each trace ≥ expected_min_score?
      - If false positives appear → judge is over-fitted, iterate
   e. DECIDE:
      - Detection rate = 100% AND false positive rate = 0% → proceed to validation
      - Detection rate < 100% → iterate (refine judge further)
      - False positive rate > 0% → iterate (judge is too aggressive)
4. VALIDATE AGAINST BROADER CORPUS:
   a. Run new judge draft against a random sample of production traces
      (not just the coded ones)
   b. Compare score distributions: old judge vs new judge
   c. Verify that the new judge finds additional instances of the same
      bug pattern (generalization — not just memorizing the coded traces)
   d. Verify no significant score shifts on unrelated dimensions
   e. Statistical significance test: Wilcoxon on paired scores
5. IF VALIDATED:
   a. PR Generator creates a PR for the new judge prompt version
   b. PR includes: bug description, coded trace examples, detection rate,
      false positive rate, broader validation results
6. AFTER JUDGE PR MERGED:
   a. Re-run batch judge with new version against recent traces
   b. Issues newly detected feed into the standard optimization loop
      (Section 6.3) for translation prompt improvement
```

### 6.6 PR Generation Flow

```
1. Select winning PromptDraft from optimization run
2. Determine target file path(s) in translated-language-service repo
3. Create git branch from main: prompt-optimization/{run_id}
4. Write new prompt file(s) with incremented version number
5. Commit with structured message
6. Push branch and create PR via GitHub API with ComparisonReport as body
7. Update OptimizationRun with PR URL
```

---

## 7\. Trace Emitter Specification

**Location**: Instrumentation added to `translated-language-service`.

**Design**: A post-translation hook (middleware, decorator, or event emitter) that serializes the trace and emits it asynchronously. Must not block the translation response.

**Emission mechanism options** (team decides):

*   Structured log to stdout (parsed by log aggregator)
*   Direct write to a message queue (SQS, Kafka)
*   HTTP POST to the Trace Store ingestion endpoint
*   CloudWatch Events / EventBridge

**Performance**: \< 5ms added latency. Fire-and-forget with local buffering and retry.

**Prompt version tracking**: Record both version identifier (e.g., "v8") AND content hash (SHA-256). Version is human-readable; hash guarantees exact reproducibility even if a version label is reused.

---

## 8\. Issue Identifier Algorithm

1.  Group judge results by (target\_language, content\_type, dimension).
2.  For each group, compute mean score, distribution, and count.
3.  Flag groups where mean \< 3.5 OR > 20% of scores are L1/L2.
4.  For flagged groups, retrieve up to 5 representative low-scoring traces.
5.  Use an LLM call to synthesize examples and judge "why" explanations into a human-readable issue description and suggested prompt area.
6.  Rank issues by `severity × frequency` where severity maps L1=5, L2=3, L3=1.

**Temporal analysis**: Compare current period vs. previous period. A dimension drop > 0.5 points triggers a regression alert.

---

## 9\. Prompt Improver Specification

### Approach

1.  Takes as input: current prompt(s), IssueReport, representative failure examples.
2.  Constructs a meta-prompt that:
    *   Provides the current prompt text (system and/or user, depending on issue area)
    *   Lists issues with judge feedback and examples
    *   Instructs the LLM to analyze root causes, then modify specific sections
    *   Requires preserving everything that works — only change what addresses issues
    *   Outputs full modified prompt + structured change log

### Guard Rails

*   Must NOT remove existing compliance rules, never-translate lists, or self-verification checklists from the system prompt.
*   Must NOT change the output format specification in user prompts.
*   These invariants are checked programmatically post-generation (verify anchor strings still exist).

---

## 10\. Model Sweeper Specification

### Purpose

Find the most cost-effective Bedrock model that maintains acceptable translation quality. Different content types and languages may have different optimal models — e.g., Haiku may suffice for simple UI strings while Sonnet is needed for compliance-heavy long-form text.

### How It Works

1.  Takes a stratified sample of production traces (same sampling strategy as Section 10's Comparative Assessor).
2.  For each candidate model, replays the same traces with the same prompt — only the model changes.
3.  **Judge model is held constant** across all candidate translations. This ensures quality scores are comparable. The judge model can be different from any candidate model.
4.  Every LLM call (translation and judge) records: `model_id`, `input_token_count`, `output_token_count`, `latency_ms`, `cost_usd`.

### Cost Calculation

Cost is computed per-call using the model's published pricing:

```
cost_usd = (input_tokens / 1000 * cost_per_1k_input) + (output_tokens / 1000 * cost_per_1k_output)
```

A pricing table is maintained in config (updated when Bedrock pricing changes):

```
{
  "anthropic.claude-sonnet-4-6-20250514-v1:0": {"input_per_1k": 0.003, "output_per_1k": 0.015},
  "anthropic.claude-haiku-4-5-20251001-v1:0": {"input_per_1k": 0.0008, "output_per_1k": 0.004}
}
```

### Recommendation Logic

1.  Filter models that meet the `quality_floor` (configurable, default 3.5 overall mean).
2.  Among qualifying models, rank by: `total_cost_usd ASC, avg_latency_ms ASC`.
3.  Flag any dimensions where the cheaper model shows statistically significant degradation vs baseline — these are caveats, not blockers (unless they drop below the dimension-level floor).

### Granular Sweep

A sweep can be scoped to specific (language, content\_type) combinations. This enables recommendations like:

*   "Use Haiku for JSON UI strings across all languages" (simple, short content)
*   "Use Sonnet for compliance text in de-de, fr-fr" (complex, high-stakes)
*   "Use Haiku for VTT subtitles in es, pt-br" (short segments, speed matters)

### Judge Cost Tracking

Judge costs are **always tracked separately** from translation costs because:

*   The judge model may differ from the translation model
*   Judge optimization is a separate concern (see Section 10a)
*   Total cost = translation cost + judge cost — both need visibility

Every `JudgeResult` records: `judge_model_id`, `judge_input_token_count`, `judge_output_token_count`, `judge_latency_ms`, `judge_cost_usd`. This enables future optimization of the judge itself (e.g., can we use Haiku for judging simple translations?).

---

## 10a. Judge Improver Specification (TDD Workflow)

### Problem: Escaped Bugs

The judge prompt (`assessment_prompt_v22`) may not test for every type of translation failure. "Escaped bugs" are translation problems that pass through the judge undetected — they receive acceptable scores (≥ 3) despite containing real issues. Examples:

*   Japanese honorific register mismatches (judge doesn't have rules for keigo levels)
*   Language-specific glossary violations (e.g., using anglicisms in fr-ca)
*   Compliance content where obligation levels are subtly altered ("must" → "should")
*   Format-specific issues the judge prompt doesn't account for (e.g., VTT timing constraints)

### TDD Analogy

The workflow mirrors test-driven development:

1.  **Write the test first**: Code traces as "failure" examples with expected scores
2.  **Watch it fail**: Confirm the current judge does NOT detect the issue
3.  **Make it pass**: Iterate the judge prompt until it detects all coded failures
4.  **Refactor**: Validate the improved judge doesn't break on passing traces or broader corpus
5.  **Ship**: PR the improved judge, then use it to drive prompt optimization

### Coded Trace Requirements

**Failure traces** (minimum 5):

*   Each tagged with: `trace_id`, `expected_dimension` (which dimension should catch this), `expected_max_score` (judge should score ≤ this), `failure_description`
*   These are the "red tests" — the judge must learn to fail them

**Passing traces** (minimum 3):

*   Each tagged with: `trace_id`, `expected_min_score` (judge should score ≥ this)
*   These are the "regression tests" — the judge must continue to pass them
*   Should cover the same dimension/language to prevent over-fitting

### Judge Improvement Meta-Prompt

The Judge Improver uses a meta-prompt similar to the Prompt Improver (Section 9) but targeting the assessment prompt:

1.  Provides the current judge prompt text
2.  Shows the coded failure traces with:
    *   Source text, translated text
    *   Current judge scores (the ones that are incorrectly high)
    *   Expected scores and why they should be lower
    *   The specific failure pattern the judge is missing
3.  Instructs the LLM to:
    *   Analyze what the current rubric lacks
    *   Add or modify scoring criteria for the relevant dimension
    *   Preserve all existing criteria (no regressions)
    *   Output the full modified judge prompt + change log

### Guard Rails

*   Must NOT remove existing dimensions or lower the bar for existing criteria
*   Must NOT change the response format (JSON structure, score range 1-5/NA)
*   New criteria must be added to the correct dimension's rubric level descriptions
*   If the issue doesn't fit any existing dimension, the Judge Improver may propose a new dimension — but this requires human approval before proceeding

### Validation Stages

| Stage | Input | Pass Criteria |
| --- | --- | --- |
| **1\. Unit test** | Coded failure traces | Detection rate = 100% (all failures scored ≤ expected\_max\_score) |
| **2\. Regression test** | Coded passing traces | False positive rate = 0% (all passing traces scored ≥ expected\_min\_score) |
| **3\. Generalization test** | Random sample of 100+ production traces | New judge finds additional instances of the same pattern (not just memorizing coded traces). No significant score shifts on unrelated dimensions. |

### After Judge PR Merges

Once the improved judge is in production:

1.  Re-run batch judge with new version against recent traces
2.  Newly detected failures surface in the Issue Identifier
3.  The standard optimization loop (Section 6.3) uses these to improve translation prompts
4.  This completes the full cycle: escaped bug → better judge → better prompts

---

## 10b. Comparative Assessor — Statistical Method

### Test Selection

**Wilcoxon signed-rank test** (paired, non-parametric) because:

*   Scores are ordinal (1-5), not continuous
*   Traces are paired (same source text, different prompt)
*   Distribution not assumed normal

### Procedure

For each dimension:

1.  Compute paired differences: `sandbox_score - production_score`
2.  Exclude pairs where both are NA or identical (ties)
3.  Run Wilcoxon signed-rank test
4.  Apply Bonferroni correction: adjusted alpha = 0.05 / 9 = 0.0056

### Effect Size

Report Cohen's d equivalent (r = Z / √N). Effect size r ≥ 0.3 = meaningful improvement.

### Sample Size Requirements

*   **Per (language, content\_type) cell**: Minimum 30 traces
*   **Overall assessment**: Minimum 100 traces total
*   **Per-dimension analysis**: Minimum 50 traces (excluding NA)

### Stratified Sampling

*   Stratify by target\_language and content\_type
*   Over-sample low-scoring traces (most informative for detecting improvement)
*   Recommended split: 60% low-scoring (any dimension ≤ 3), 40% random

### Decision Logic

*   **Improved**: At least one dimension significantly better AND none significantly worse
*   **Plateau**: No dimension significantly different in either direction → stop iterating
*   **Regressed**: At least one dimension significantly worse → discard draft

### Plateau Detection

Between iterations: if `|delta_N - delta_N-1| < 0.05` on mean score → declare plateau and stop.

---

## 11\. Composable Prompt Architecture

### Current State (Monolithic)

Two prompts per translation:

1.  **System prompt** (`translation_system_prompt_v8`): ~525 lines — translator role, 5-layer process, dialect rules, compliance rules, terminology, idiom handling, self-verification.
2.  **User prompt** (format-specific): Format instructions + source text.

### Target State (Composable)

System prompt decomposed into base + injectable modules:

```
┌────────────────────────────────────────────────────────────┐
│  BASE SYSTEM PROMPT                                        │
│  • Role definition, core mandate, translation process      │
│  • Quality priorities, self-verification checklist          │
│                                                            │
│  [INJECTION POINT: dialect_rules]                          │
│  [INJECTION POINT: compliance_rules]                       │
│  [INJECTION POINT: terminology]                            │
│  [INJECTION POINT: glossary]                               │
│  [INJECTION POINT: language_specific_rules]                │
│  [INJECTION POINT: tone_rules]                             │
└────────────────────────────────────────────────────────────┘
```

### Module Types

| Module Type | Scope | Example |
| --- | --- | --- |
| `dialect_rules` | Per-language or per-language-family | French variants table (fr-fr vs fr-ca) |
| `compliance_rules` | Global | Never-translate list, obligation level rules |
| `terminology` | Per-language or global | Business terms table |
| `glossary` | Per-language, per-client, or per-domain | Client-specific term translations |
| `language_specific_rules` | Per-language | Japanese honorifics, Arabic text direction |
| `tone_rules` | Per-content-type or global | Filler word mapping, energy mapping |

### Injection Mechanism

Base prompt contains named injection points (e.g., `<!-- MODULE: glossary -->`). At assembly time:

1.  Load base system prompt
2.  Resolve modules for (target\_language, content\_type, client/domain overrides)
3.  Insert module content at injection points
4.  Assembled prompt sent to Bedrock

### Optimization Targeting

When Issue Identifier detects a language-specific issue (e.g., fr-ca dialect), Prompt Improver targets only the `dialect_rules` module. Sandbox replay tests fr-ca traces specifically while verifying other languages are unaffected.

### Migration Path

1.  **Phase 1**: Monolithic prompts. Tool works with whole prompts.
2.  **Phase 2**: Decompose system prompt into base + modules. Tool targets modules.
3.  **Phase 3**: Add glossary and language-specific modules. Tool generates and improves these independently.

---

## 12\. Glossary and Injection System

### Glossary Schema

```
{
  "glossary_id": "uuid",
  "name": "fr-ca-corporate-elearning",
  "version": "v3",
  "target_language": "fr-ca",
  "scope": "global|client|domain",
  "client_id": "string|null",
  "domain": "compliance|soft-skills|technical|all",

  "entries": [
    {
      "source_term": "onboarding",
      "source_language": "en",
      "target_term": "intégration",
      "context": "Employee onboarding process",
      "notes": "Never use 'onboarding' as an anglicism in fr-ca",
      "mandatory": true
    }
  ]
}
```

### Injection Logic

1.  Determine target\_language from translation request
2.  Query glossaries matching (target\_language, client\_id, domain)
3.  Merge with priority: client > domain > global
4.  Format as markdown table for injection at glossary injection point

### Glossary in the Optimization Loop

When Issue Identifier detects consistent term mistranslation for a language:

1.  Issue classified as terminology
2.  Prompt Improver generates new glossary entries (not prompt text changes)
3.  Sandbox Replayer injects updated glossary
4.  If improved, glossary included in PR

---

## 12a. Industry Standards Alignment

### Standards Adopted

This tool's data model and conventions are informed by current LLM observability standards to ensure compatibility and follow best practices, while remaining lightweight and self-contained.

| Standard | What we adopt | What we skip |
| --- | --- | --- |
| **OpenInference** (Arize Phoenix) | Attribute naming conventions (`llm.model_name`, `llm.token_count.*`, `llm.cost.*`, `llm.prompt_template.version`). Span kinds (`LLM`, `EVALUATOR`, `CHAIN`, `PROMPT`). | Full OTel collector pipeline. Phoenix-specific dataset management. |
| **OpenTelemetry GenAI** | Provider-specific conventions for Bedrock (`gen_ai.provider.name: aws.bedrock`). Opt-in content recording principle. | Full OTel SDK instrumentation. Trace context propagation (we're single-turn). |
| **Braintrust** (design pattern) | Unified data model — logs and experiments share the same structure. Three-tier scoring (deterministic + LLM-as-judge + human). | SaaS platform dependency. Playground UI. |
| **LangSmith** (design pattern) | Structured annotation model (score + label + comment + annotator). Annotation as a first-class entity. | Annotation queues with reviewer assignment. LangChain-specific integration. |
| **Arize Phoenix** (design pattern) | Project abstraction for scoping traces. Hierarchical trace → span model. | Auto-instrumentation SDKs. Embedding analysis. |

### Design Decisions

**OpenInference attribute naming** — Our trace schema uses OpenInference-aligned attribute names. This means traces can optionally be forwarded to Phoenix or any OTel-compatible backend without transformation.

**Opt-in content recording** — Following OTel GenAI guidance, full prompt/completion content is stored by default (needed for our judge workflow), but the Trace Emitter supports a `content_recording: off` mode that captures only metadata, tokens, cost, and latency. Useful for privacy-sensitive projects.

**Logs === Experiments** — Following Braintrust's principle, a production trace and a sandbox replay trace have the same schema. The `source` field distinguishes them. This means any trace can become a test case, and any scorer works in both contexts.

**Three-tier scoring** — The tool supports:

*   **Deterministic scorers**: Format validation (JSON structure survived?), completeness checks (all rows translated?), placeholder preservation. Run instantly, no LLM cost.
*   **LLM-as-judge**: The 9-dimension assessment prompt. Configurable per project.
*   **Human annotation**: Structured scores via the annotation panel, enabling calibration of the LLM judge against human judgment.

**Lightweight by default** — No external dependencies required. Trace storage is pluggable (team decides: JSON files, PostgreSQL, DynamoDB, S3). No OTel collector required. No SaaS accounts. The tool runs standalone.

---

## 13\. UI Wireframes

### Global: Project Selector

**Location**: Top-left of every page, always visible.

**Behaviour**: Dropdown showing all projects with environment badge (green = production, yellow = QA, grey = dev). Selecting a project scopes all data views, filters, and actions. Last-used project remembered per session.

**Quick actions**: "New Project" button. "Project Settings" link (opens config for annotation categories, judge prompt, quality floor, etc.).

### 13.1 Dashboard (Landing Page)

**Filter bar**: Language multi-select, content type multi-select, date range picker. **Project context** shown as a header badge.

**Section 1 — Overall Health**: 9 cards (one per dimension). Each shows: name, mean score (large), trend arrow, sparkline (30 days). Color-coded: green (≥ 4.0), yellow (3.0–3.9), red (\< 3.0).

**Section 2 — Language Heatmap**: Matrix — languages as rows, dimensions as columns. Cell color = mean score. Click cell → drill-down.

**Section 3 — Active Issues**: Table from latest IssueReport. Columns: severity, dimension, languages, content types, frequency, description.

**Section 4 — Recent Optimization Runs**: Table. Columns: run\_id, status, trigger, scope, iterations, outcome, PR URL.

### 13.2 Issue Drill-Down

Shows: issue description, affected traces (paginated with source/translated snippets, judge scores/explanations), score distribution histogram, trend over time.

**Action**: "Start Optimization Run" button pre-filled with issue's scope.

### 13.2a Trace Explorer

**Layout**: Full-page searchable trace table with inline detail expansion.

**Filter bar**: Combined filters for: language, content type, date range, score range (any dimension), source (production/sandbox/sweep), annotation labels (multi-select from project's axial coding taxonomy), has-annotations toggle, annotator, free-text search (searches source text, translated text, judge "why" explanations).

**Table columns**: Trace ID (truncated), timestamp, source/target language, content type, overall score (color-coded), annotation count (badge), source tag.

**Row expansion**: Clicking a trace row expands to show:

*   **Left panel**: Full source text and translated text (side-by-side if space, stacked on narrow screens)
*   **Right panel**: Judge result — all 9 dimension scores with labels, color-coded bars, and "why" explanations
*   **Bottom panel**: Annotation area (see 13.2b)

**Bulk actions**: Select multiple traces → "Apply label", "Export selection", "Add to Judge TDD test suite"

### 13.2b Annotation Panel (within Trace Explorer)

**Layout**: Panel below the trace detail, always visible when a trace is expanded.

**Open coding section**:

*   Text area for free-form comments
*   "Add comment" button
*   Existing comments shown as a thread (newest first) with annotator name and timestamp
*   Edit/delete on own comments

**Axial coding section**:

*   Row of label chips from the project's annotation categories (configured in Project settings)
*   Click to toggle — applied labels are highlighted
*   Count of traces with each label shown as a badge
*   "Manage categories" link → opens project settings to add/edit/remove categories

**Human scoring section** (collapsible, for calibration):

*   Dimension dropdowns mirroring the judge's 9 dimensions
*   Score selector (1-5, NA) + free-text "why" for each
*   Used to record human judgment alongside LLM judge — enables calibration analysis

**Quick actions**:

*   "Flag as judge false positive" (shortcut: applies label + opens comment box)
*   "Flag as judge false negative" (same)
*   "Add to TDD test suite" → opens dialog to classify as failure or passing trace for a Judge TDD run

### 13.3 Optimization Run Detail

**Step 1 — Issue Analysis**: Shows IssueReport.  
**Step 2 — Iterations**: Accordion panels per iteration. Each shows: prompt diff, comparison scores, per-dimension deltas, before/after examples.  
**Step 3 — Final Result**: Overall comparison, regression check, Approve/Reject buttons, PR link.

### 13.4 Before/After Comparison

Two-column: production translation (left) vs sandbox (right). Per-dimension scores with deltas highlighted above. Judge "why" explanations below.

### 13.5 Model Sweep Results

**Layout**: Comparison table with models as columns and metrics as rows.

**Section 1 — Model Comparison Table**: Rows for each dimension's mean score, overall mean, pass rate, avg cost/trace, avg latency. Cells color-coded: green (meets floor), yellow (marginal), red (below floor). Baseline model column highlighted.

**Section 2 — Cost/Quality Scatter Plot**: X-axis = cost per trace, Y-axis = overall mean score. Each model is a dot. Quality floor drawn as horizontal line. Pareto frontier highlighted.

**Section 3 — Dimension Breakdown**: Expandable per-dimension rows showing per-model scores with statistical significance indicators (e.g., "Haiku: 3.8 (p=0.003 vs baseline)").

**Section 4 — Speed Comparison**: Bar chart showing p50/p95 latency per model. Separate bars for translation vs judge latency.

**Action**: "Apply recommendation" button → triggers optimization run with the recommended model, or surfaces a cost comparison for the current production model vs the recommendation.

### 13.6 Judge TDD Workspace

**Layout**: Multi-step workflow view.

**Step 1 — Bug Definition**: Text input for bug description. Category selector. Link to coded traces.

**Step 2 — Trace Coding**: Table of candidate traces. PM can browse traces, view source/translation/judge scores, and tag as "failure" or "passing" with expected scores. Minimum count indicators (e.g., "3/5 failure traces coded").

**Step 3 — Iteration Progress**: Shows each iteration's results. For each coded failure trace: current judge score vs expected score, pass/fail indicator. Detection rate meter (e.g., "4/5 — 80%"). False positive rate for passing traces.

**Step 4 — Validation**: Broader corpus results. Score distribution histograms (old judge vs new judge). Count of newly detected instances. Dimension-level regression check.

**Step 5 — Result**: Final judge prompt diff. Approve/Reject buttons. PR link.

### 13.7 Cost & Speed Dashboard

**Layout**: Dedicated dashboard tab for operational cost visibility.

**Section 1 — Cost Over Time**: Stacked area chart. Separate series for translation calls, judge calls, sandbox replays, model sweeps. Filterable by model.

**Section 2 — Cost Breakdown Table**: Rows per model. Columns: step (translation/judge/sweep), call count, total input tokens, total output tokens, total cost, avg cost/call, avg latency.

**Section 3 — Model Efficiency Ranking**: Table showing each model's quality-per-dollar ratio. Sortable by any column.

---

## 14\. CLI Specifications

### Full Optimization

```
tpot optimize \
  --language fr-ca,pt-br \
  --content-type text,vtt \
  --since 2026-03-12 \
  --until 2026-03-19 \
  --max-iterations 5 \
  --auto-pr \
  --cost-cap 50.00
```

### Manual Prompt Test

```
tpot replay \
  --prompt-file ./my-improved-system-prompt.md \
  --prompt-type system_prompt \
  --language fr-ca \
  --sample-size 100
```

### Judge Batch Run

```
tpot judge \
  --since 2026-03-18 \
  --sample-rate 0.1 \
  --language fr-ca
```

### Quality Report

```
tpot report \
  --since 2026-03-01 \
  --format markdown \
  --output quality-report.md
```

### Model Sweep

```
tpot sweep \
  --models sonnet-4.6,haiku-4.5 \
  --judge-model sonnet-4.6 \
  --language fr-ca,de-de,ja \
  --content-type text,vtt \
  --sample-size 100 \
  --quality-floor 3.5
```

Flags:

*   `--models`: Comma-separated model aliases (mapped to Bedrock model IDs in config)
*   `--judge-model`: Model to use for judging (default: same as production baseline)
*   `--quality-floor`: Minimum acceptable mean score (default: 3.5)

### Judge TDD

```
tpot judge-tdd \
  --bug "Judge misses Japanese honorific register mismatches" \
  --category language_specific_rules \
  --failure-traces trace-id-1,trace-id-2,trace-id-3,trace-id-4,trace-id-5 \
  --passing-traces trace-id-6,trace-id-7,trace-id-8 \
  --max-iterations 5 \
  --auto-pr
```

Or interactively tag traces first:

```
tpot judge-tdd code \
  --trace-id abc123 \
  --type failure \
  --dimension dialect_consistency \
  --expected-max-score 2 \
  --description "Casual register when source uses formal keigo"
```

### Cost Report

```
tpot costs \
  --since 2026-03-01 \
  --group-by model,step \
  --format table
```

Shows cost, token usage, and latency breakdown by model and step (translation vs judge vs sandbox).

### Status

```
tpot status --run-id <uuid>
```

---

## 15\. Non-Functional Requirements

### Performance

| Requirement | Target |
| --- | --- |
| Trace emission latency (added to production) | \< 5ms |
| Batch judge throughput | 1,000 traces/hour |
| Sandbox replay throughput | 500 traces/hour |
| UI dashboard load time | \< 3 seconds |
| Optimization run (100 traces, 3 iterations) | \< 4 hours |

### Security

*   Bedrock API credentials in secrets manager
*   Trace data may contain PII — apply same data handling as production
*   GitHub API token with minimal scope (repo read/write, PR create) in secrets manager
*   API authentication on all endpoints
*   RBAC: PMs view dashboards and trigger runs; Engineers access CLI and all APIs; System uses service accounts

### Observability

*   Structured JSON logging for all components
*   Metrics: traces/day, judge results/day, runs triggered, Bedrock calls, errors, costs
*   Alerting: ingestion failures, judge error rate > 5%, run failures, rate limit hits
*   Full audit trail per optimization run: every LLM call logged with prompt/response

### Cost Management

*   Estimated per-run: ~200 traces × (1 replay + 1 judge) × ~5K tokens = ~2M tokens/iteration. At Sonnet 4.6 pricing: ~$6/iteration, ~$30 for 5-iteration run.
*   Cost estimation endpoint before starting runs
*   Cost cap flag on CLI and UI
*   Dashboard showing accumulated Bedrock spend
*   **Every LLM call records**: `model_id`, `input_token_count`, `output_token_count`, `latency_ms`, `cost_usd`
*   **Translation and judge costs tracked separately** — judge calls tag their metrics in `JudgeResult`, translation calls in `TranslationTrace`/`SandboxTrace`
*   **Per-step cost visibility**: Cost dashboard breaks down by step (production translation, judge, sandbox replay, model sweep, judge TDD) and by model
*   **Model pricing config**: Maintained in a config file; used to compute `cost_usd` per call; updated when Bedrock pricing changes

---

## 16\. Phased Delivery Plan

### Phase 1: Foundation — Projects, Traces, and Storage (3–4 weeks)

**Goal**: Get the generic foundation in place with production data flowing for the translation project.

*   Implement Project model and API (CRUD, configuration, annotation taxonomy)
*   Implement Trace Store with ingestion, query, and explorer APIs
*   Implement Trace Emitter in `translated-language-service`
*   Build Trace Explorer UI with filter/search and inline detail expansion
*   Implement Annotation model and API (open coding + axial coding)
*   Build Annotation Panel UI (comment threads, label chips, human scoring)
*   Create first project: "Translation - Production"
*   Deploy and verify 100% trace capture for all content types
*   Build basic CLI: `tpot judge`

**Exit criteria**: All production translations captured as traces in the Translation project. Trace Explorer functional with annotation capabilities. Project switching works.

### Phase 2: Production Judge and Quality Baseline (2–3 weeks)

**Goal**: Establish quality visibility.

*   Implement Production Judge (batch mode with sampling)
*   Build JudgeResult storage and query API
*   Build aggregation/metrics API
*   Implement web dashboard (health cards, language heatmap)
*   Run initial batch assessment for baseline scores

**Exit criteria**: Dashboard showing quality metrics by language and dimension. Baseline established.

### Phase 3: Issue Detection and Prompt Improvement (3–4 weeks)

**Goal**: Close the loop from data to action.

*   Implement Issue Identifier
*   Implement Prompt Improver
*   Implement Sandbox Replayer
*   Implement Comparative Assessor
*   Build CLI: `tpot optimize`, `tpot replay`
*   Build UI: optimization run trigger, iteration review, before/after comparison

**Exit criteria**: End-to-end optimization run completes via CLI, producing a validated prompt improvement.

### Phase 4: PR Generation and Automation (1–2 weeks)

**Goal**: Ship improvements to production.

*   Implement PR Generator
*   Build UI: approve/reject workflow
*   Add threshold-breach automatic triggers
*   Add scheduled nightly judge batch runs

**Exit criteria**: Validated prompt improvement results in a merged PR.

### Phase 5: Model Sweep and Cost Optimization (2–3 weeks)

**Goal**: Find the most cost-effective model configuration.

*   Implement Model Sweeper component
*   Add cost/speed tracking to all LLM calls (translation AND judge, tracked separately)
*   Build model pricing configuration
*   Build CLI: `tpot sweep`, `tpot costs`
*   Build UI: model sweep results, cost/speed dashboard
*   Run initial sweep across available Bedrock models

**Exit criteria**: Model sweep produces a recommendation with quality/cost/speed trade-off data. Cost dashboard shows per-model, per-step breakdown.

### Phase 6: Judge TDD Workflow (2–3 weeks)

**Goal**: Enable systematic judge improvement for escaped bugs.

*   Implement Judge Improver component
*   Build trace coding API (tag traces as failure/passing)
*   Implement TDD iteration loop (iterate → test → validate → PR)
*   Build CLI: `tpot judge-tdd`, `tpot judge-tdd code`
*   Build UI: judge TDD workspace (trace coding, iteration progress, validation)
*   Update PR Generator to handle judge prompt PRs

**Exit criteria**: End-to-end judge TDD cycle completes — escaped bug coded, judge improved, validated, PR raised.

### Phase 7: Composable Prompts and Glossaries (3–4 weeks)

**Goal**: Granular, targeted optimization.

*   Design and implement composable prompt module system in production service
*   Update Trace Emitter to record prompt modules
*   Update Prompt Improver to target individual modules
*   Implement glossary storage and injection system
*   Update Sandbox Replayer for composable prompts

**Exit criteria**: Optimization run targets and improves a single module (e.g., fr-ca glossary) without affecting other languages.

### Phase 8: Polish and Handoff (1–2 weeks)

*   Dashboard polish, drill-downs, export
*   Documentation and runbooks
*   Load testing and performance tuning

---

## 17\. Open Questions and Risks

### Open Questions

| # | Question | Impact | Recommendation |
| --- | --- | --- | --- |
| 1 | Where does `translated-language-service` store its prompts? Files in repo, database, or external source? | Affects Trace Emitter (version tracking) and PR Generator (file paths) | Investigate repo structure before Phase 1 |
| 2 | Does the production service have a staging environment? | Affects whether sandbox is the only validation or if staging rollout exists | If staging exists, add deploy-to-staging step before PR |
| 3 | Bedrock rate limit for the production account? Separate inference profile available? | Affects judge and sandbox throughput | Request dedicated inference profile to avoid production contention |
| 4 | Should the judge model be the same as translation model, or could a cheaper model be used? | Cost impact — judge calls could double Bedrock spend | Same model recommended for consistency; evaluate alternatives after baseline |
| 5 | How are prompt versions tracked today? Existing versioning scheme? | Affects trace schema and version tracking | Align with existing scheme or introduce one |
| 6 | Existing content taxonomy mapping lo\_ids to content types/languages? | Affects trace enrichment and filtering | Use existing taxonomy if available |
| 7 | GitHub permissions for the `CoorpAcademy/translated-language-service` repo? | Affects PR Generator | Verify branch protection rules and required reviewers |
| 8 | Which Bedrock models are available in the production account? | Determines model sweep candidates | Inventory available models and their inference profile limits |
| 9 | Can we use a cheaper model for judging (e.g., Haiku for judging simple content)? | Major cost impact — judge calls are ~50% of total cost | Start with same model as translation; sweep judge models separately after baseline |
| 10 | How should the judge prompt be versioned in the production repo? Same directory as translation prompts? | Affects Judge TDD PR Generator | Align with translation prompt versioning scheme |
| 11 | What other LLM operations beyond translation should be traced? (e.g., content classification, relevance scoring) | Determines which additional projects to create and whether the generic abstraction covers all cases | Start with translation; add a second project early to validate the generic model |
| 12 | Should annotation data be exportable for external research tools (e.g., Atlas.ti, Dovetail)? | Affects annotation schema and export API | Add CSV/JSON export from annotations as a low-cost feature |
| 13 | Do we want to support OpenTelemetry trace export for forwarding to external backends (Phoenix, Grafana)? | Determines if we need OTel-compatible export | Adopt OpenInference attribute naming now; add OTLP export as optional later |

### Risks

| # | Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- | --- |
| 1 | **Judge reliability**: LLM judge may score inconsistently for subjective dimensions (tone, cultural relevance). | Medium | High | Calibrate against human assessments (POC already has this). Periodic human spot-checks. |
| 2 | **Prompt improvement quality**: LLM may generate changes that look good but don't improve translations. | Medium | Medium | Sandbox replay is the safety net. Bad prompts are caught before shipping. |
| 3 | **Bedrock cost**: Replay + judge doubles LLM cost per sampled trace. | Low | Medium | Cost caps, sampling, estimation before runs. |
| 4 | **Regression introduction**: Improving one dimension may degrade another. | Medium | High | Comparative Assessor blocks PRs with any statistically significant regression. |
| 5 | **Content-type interaction**: Shared system prompt change for one type may degrade another. | Medium | High | Test across all content types in sandbox. Composable prompts (Phase 5) eliminates this for module changes. |
| 6 | **Low-resource language coverage**: Judge less reliable for languages with less training data. | Medium | Medium | Flag high-variance languages. Require human review for low-resource language optimization. |
| 7 | **Model sweep invalidation**: Bedrock model updates or pricing changes can invalidate sweep results. | Medium | Low | Timestamp all sweep results. Re-run sweeps quarterly or when model versions change. |
| 8 | **Judge over-fitting in TDD**: Judge changes that detect coded failures may not generalize to unseen traces. | Medium | Medium | The broader corpus validation step (Stage 3) catches this. Minimum 100 random traces required. |
| 9 | **Judge dimension bloat**: Repeated TDD cycles may add too many criteria, making the judge prompt too long or conflicting. | Low | Medium | Periodic judge prompt review. Track judge prompt token count over time. Set a ceiling for judge prompt length. |

---

## Reference: Key Files from Existing POC

These files from the POC (`poc_translation_quality_assessor`) contain patterns and content to be reused:

| File | Relevance |
| --- | --- |
| `prompts/assessment_prompt_v22.md` | The 9-dimension judge prompt — Production Judge must use this rubric |
| `prompts/translation_system_prompt_v8.md` | Current shared system prompt — Prompt Improver's primary target |
| `prompt_tuner.py` (lines 6100-6220) | `generate_ui_compare_prompt_improvement` — reference pattern for Prompt Improver meta-prompt |
| `dimension_parser.py` | Dynamic dimension parsing — pattern for keeping dimensions in sync with prompt changes |
| `critical_failure_analysis.md` | Real failure patterns — Issue Identifier's clustering should detect these categories |