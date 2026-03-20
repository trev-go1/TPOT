# TPOT — Translation Prompt Optimization Tool

TPOT is an end-to-end platform for monitoring, evaluating, and automatically improving LLM translation prompts. It captures structured traces from every production translation call, runs a 9-dimension quality judge against them, identifies systematic weaknesses, generates improved prompts using an LLM, validates improvements in a sandbox, and raises pull requests with evidence — all without human intervention.

While built for Go1's translation pipeline, TPOT's core architecture is generic. Any single-turn LLM operation that follows the pattern `Input → Prompt → LLM → Output → Judge → Scores` can be instrumented, evaluated, and optimized. A project abstraction separates traces by system and environment, making it reusable across translation, classification, summarization, or any other LLM workload.

---

## Table of Contents

- [How It Works](#how-it-works)
- [Architecture](#architecture)
- [Getting Started](#getting-started)
- [Features](#features)
  - [Trace Capture and Storage](#trace-capture-and-storage)
  - [9-Dimension Quality Judge](#9-dimension-quality-judge)
  - [Quality Dashboard](#quality-dashboard)
  - [Trace Explorer and Annotations](#trace-explorer-and-annotations)
  - [Automated Issue Detection](#automated-issue-detection)
  - [Prompt Optimization Loop](#prompt-optimization-loop)
  - [Model Sweep](#model-sweep)
  - [Judge TDD Workflow](#judge-tdd-workflow)
  - [Cost and Speed Tracking](#cost-and-speed-tracking)
  - [PR Generation](#pr-generation)
  - [CLI](#cli)
  - [Multi-Project Support](#multi-project-support)
- [API Reference](#api-reference)
- [Data Model](#data-model)
- [Configuration](#configuration)
- [Tech Stack](#tech-stack)

---

## How It Works

TPOT closes the feedback loop between production translation quality and prompt engineering:

```
Production translations
        │
        ▼
   Trace capture ──────────────────────────────┐
        │                                       │
        ▼                                       │
   9-dimension judge ──► Quality dashboard      │
        │                                       │
        ▼                                       │
   Issue detection ──► "fr-ca dialect scores    │
        │                 are low"              │
        ▼                                       │
   Prompt improver ──► LLM generates better     │
        │                prompt                 │
        ▼                                       │
   Sandbox replay ──► Re-translates historical  │
        │               traces with new prompt  │
        ▼                                       │
   Comparative assessor ──► Wilcoxon test:      │
        │                    "Improved? Yes."   │
        ▼                                       │
   PR generator ──► Opens PR with evidence      │
        │                                       │
        ▼                                       │
   Merge ──► Production uses improved prompt ───┘
```

The loop is fully automated. A human reviews the PR, but everything from issue detection to evidence generation happens unattended. A single optimization cycle (100 traces, 3 iterations) typically completes in under 4 hours.

---

## Architecture

TPOT is a monorepo with three packages:

```
TPOT/
├── backend/     Python FastAPI REST API + SQLite database
├── frontend/    React + TypeScript single-page application
└── cli/         Python CLI for engineers and CI/CD
```

### Component Map

```
┌─────────────────────────────────────────────────────────┐
│                 Production Service                       │
│            (translated-language-service)                  │
│                                                          │
│  Trace Emitter ──► emits TranslationTrace per call       │
└─────────────────────┬────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│                    TPOT Backend                           │
│                                                          │
│  Trace Store         ──  Stores all traces, queryable    │
│  Production Judge    ──  9-dimension LLM assessment      │
│  Issue Identifier    ──  Clusters low scores             │
│  Prompt Improver     ──  LLM-driven prompt modification  │
│  Sandbox Replayer    ──  Replays traces with new prompts │
│  Comparative Assessor ── Wilcoxon statistical tests      │
│  Model Sweeper       ──  Multi-model cost/quality sweep  │
│  Judge Improver      ──  TDD-style judge refinement      │
│  PR Generator        ──  GitHub branch + PR creation     │
└──────────┬─────────────────────────┬────────────────────┘
           │                         │
     ┌─────▼─────┐          ┌───────▼───────┐
     │  Web UI   │          │     CLI       │
     │  (PMs)    │          │  (Engineers)  │
     └───────────┘          └───────────────┘
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- [uv](https://docs.astral.sh/uv/) (Python package manager)

### Quick Start

```bash
# 1. Clone and enter the directory
cd TPOT

# 2. Set up the backend
cd backend
uv venv --python 3.13
uv pip install fastapi "uvicorn[standard]" "sqlalchemy[asyncio]" aiosqlite \
  alembic pydantic-settings python-dotenv scipy httpx
cd ..

# 3. Set up the frontend
cd frontend
npm install
cd ..

# 4. Start both servers
./scripts/dev.sh

# 5. Seed sample data (in another terminal)
backend/.venv/bin/python scripts/seed.py
```

After seeding, open:
- **Frontend**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs

The seed script creates a "Translation - Production" project with 30 sample traces across 10 languages and 5 content types, each with judge results showing realistic quality patterns (fr-ca dialect issues, compliance gaps, VTT format problems).

### Environment Variables

Copy `.env.example` to `backend/.env`:

```bash
DATABASE_URL=sqlite+aiosqlite:///./tpot.db   # SQLite for dev; PostgreSQL for prod
CORS_ORIGINS=http://localhost:5173
LOG_LEVEL=info
AWS_REGION=us-east-1                          # For Bedrock API calls
GITHUB_TOKEN=                                 # For PR generation
```

---

## Features

### Trace Capture and Storage

Every production translation call produces a structured trace — the atomic unit of data in TPOT.

A trace records:
- **Input**: Source text, source language, target language, content type
- **Prompt**: System prompt version + hash, user prompt version + hash, prompt modules
- **Model**: Model ID, parameters (temperature, max tokens)
- **Output**: Translated text
- **Metrics**: Input/output token counts, latency (ms), cost (USD)
- **Context**: Request ID, content provider, learning object ID

Traces follow the **unified data model** principle: a production trace, a sandbox replay, and a model sweep trace all share the same schema. The `source` field (production | sandbox | sweep) distinguishes them. This means any trace can become a test case, and the same judge works in every context.

**OpenInference-aligned attributes** — Trace fields use naming conventions compatible with Arize Phoenix and OpenTelemetry GenAI semantic conventions, enabling optional forwarding to external observability backends.

### 9-Dimension Quality Judge

The judge is an LLM-as-a-judge that assesses every translation across nine dimensions:

| Dimension | What it measures |
|-----------|-----------------|
| **Translation Coverage** | Is the full source text translated? No omissions or additions? |
| **Accuracy & Meaning** | Does the translation preserve the original meaning? |
| **Compliance & Legal Integrity** | Are obligation levels preserved? ("must" stays "must", not "should") |
| **Dialect Consistency** | Does the translation use the correct regional variant? (fr-ca vs fr-fr) |
| **Grammar** | Is the translation grammatically correct in the target language? |
| **Sentence Flow & Clarity** | Does the translation read naturally? |
| **Consistency Across Translation** | Are terms translated consistently throughout? |
| **Cultural Relevance** | Are idioms and cultural references appropriately adapted? |
| **Tone & Formality** | Does the tone match the source material? |

Each dimension receives a score from 1 (Poor) to 5 (Excellent), or NA when not applicable (e.g., compliance on non-compliance content). The judge provides a `why` explanation for every score.

Judge metrics are tracked separately from translation metrics — the judge's own token usage, latency, and cost are recorded on every `JudgeResult`, enabling future optimization of the judge itself.

### Quality Dashboard

The dashboard provides at-a-glance quality visibility:

- **Dimension Cards** — 9 cards showing mean score, sample count, and score distribution for each dimension. Color-coded: green (>=4.0), yellow (3.0-3.9), red (<3.0).
- **Language Heatmap** — Matrix of languages x dimensions. Cells show mean scores with color coding. Click any cell to jump to the Trace Explorer with that filter applied.
- **Active Issues** — Table of identified quality problems ranked by severity x frequency.
- **Recent Optimization Runs** — Status, trigger, iteration count, and PR links for recent runs.

All views are filterable by date range and scoped to the current project.

### Trace Explorer and Annotations

The Trace Explorer is a full-featured data browser for investigating translation quality:

**Filtering** — Combined filters for language, content type, date range, score range, source (production/sandbox/sweep), annotation labels, free-text search across source text, translated text, and judge explanations.

**Trace Detail** — Expanding a trace shows:
- Source text and translated text side-by-side
- All 9 judge dimension scores with color-coded bars and explanations
- Trace metadata (model, tokens, latency, cost)

**Annotation Panel** — Three types of annotation for qualitative analysis:

1. **Open Coding** (exploratory) — Free-form comments on any trace. Used during early investigation to discover patterns. Comment threads support edit and delete.

2. **Axial Coding** (categorical) — Apply predefined labels from the project's taxonomy. Labels are configured per project (e.g., "dialect_error", "glossary_violation", "false_positive_judge"). Click to toggle, multiple labels per trace. Label counts are tracked and searchable.

3. **Human Scoring** (calibration) — Record human judgment alongside the LLM judge for any dimension. Used to measure judge accuracy and identify escaped bugs.

**Quick Actions** — "Flag as judge false positive", "Flag as judge false negative", "Add to TDD test suite" — shortcuts that combine label application with navigation to the relevant workflow.

### Automated Issue Detection

The Issue Identifier analyzes judge results to find systematic quality problems:

1. **Group** judge results by (target language, content type, dimension)
2. **Compute** mean score, distribution, and count per group
3. **Flag** groups where mean < quality floor (default 3.5) OR > 20% of scores are 1-2
4. **Retrieve** up to 5 representative low-scoring traces per flagged group
5. **Synthesize** examples and judge explanations into a human-readable issue description using an LLM call
6. **Rank** by severity x frequency (severity: L1=5, L2=3, L3=1)

**Temporal analysis** compares the current period vs the previous period. A dimension drop > 0.5 points triggers a regression alert.

### Prompt Optimization Loop

The optimization loop is the core automated workflow:

```
1. TRIGGER     Manual (UI/CLI) or automatic (threshold breach)
2. ANALYZE     Run Issue Identifier → IssueReport
3. ITERATE     (up to max_iterations, default 5):
   a. IMPROVE  Prompt Improver generates a PromptDraft
   b. REPLAY   Sandbox Replayer re-translates sample traces
   c. ASSESS   Comparative Assessor judges and compares
   d. DECIDE   Improved → continue | Plateau → stop | Regressed → discard
4. SELECT      Best draft across all iterations
5. PR          Generate PR with evidence
6. NOTIFY      Alert via configured channel
```

**Prompt Improver** — Constructs a meta-prompt containing the current prompt text, identified issues with judge feedback and examples, and instructions to modify specific sections while preserving everything that works. Guard rails verify that compliance rules, never-translate lists, and output format specifications survive every modification.

**Sandbox Replayer** — Re-runs historical traces through the new prompt on the same Bedrock model. Everything except the prompt is held constant, isolating the effect of the change.

**Comparative Assessor** — Statistical comparison using:
- **Wilcoxon signed-rank test** (paired, non-parametric) per dimension
- **Bonferroni correction** (adjusted alpha = 0.05 / 9 dimensions = 0.0056)
- **Cohen's d effect size** (r >= 0.3 = meaningful improvement)
- **Stratified sampling**: 60% low-scoring traces, 40% random
- **Decision logic**: Improved (at least one dimension significantly better, none worse) | Plateau (no significant differences) | Regressed (any dimension significantly worse)
- **Plateau detection**: If |delta_N - delta_N-1| < 0.05 between iterations, stop

**Minimum sample sizes**: 30 traces per (language, content type) cell, 100 total, 50 per dimension (excluding NA).

### Model Sweep

The Model Sweeper finds the most cost-effective Bedrock model that maintains acceptable quality:

1. Select candidate models (e.g., Sonnet 4.6, Haiku 4.5)
2. Replay the same traces through each model — same prompt, different model
3. Judge every translation using a **fixed judge model** (ensuring comparable scores)
4. Compute per-model: quality scores, pass rate, cost, latency percentiles
5. Recommend the model that meets the quality floor at lowest cost

The UI shows:
- **Comparison Table** — Models as columns, metrics as rows, color-coded cells
- **Cost vs Quality Scatter** — Pareto frontier visualization with quality floor reference line
- **Speed Comparison** — p50/p95 latency bar chart per model

Sweeps can be scoped to specific (language, content type) combinations, enabling granular recommendations like "Use Haiku for JSON UI strings, Sonnet for compliance text."

### Judge TDD Workflow

When the judge misses a real translation problem (an "escaped bug"), the Judge TDD workflow improves the judge prompt using test-driven development:

```
1. DISCOVER    Identify a translation problem the judge missed
2. CODE        Tag traces as "failure" (should fail) or "passing" (should pass)
               Minimum: 5 failure traces, 3 passing traces
3. ITERATE     Loop:
   a. IMPROVE  LLM generates improved judge prompt targeting the gap
   b. TEST     Run against coded failure traces — detection rate?
   c. REGRESS  Run against coded passing traces — false positive rate?
   d. DECIDE   100% detection + 0% false positives → validate
4. VALIDATE    Run against 100+ random production traces
               Verify generalization (finds new instances, not just memorized ones)
               Verify no score shifts on unrelated dimensions
5. PR          Raise PR for improved judge prompt with evidence
6. CASCADE     After merge: re-run batch judge → new issues → standard optimization loop
```

This completes the full cycle: escaped bug → better judge → better prompts.

### Cost and Speed Tracking

Every LLM call records `model_id`, `input_token_count`, `output_token_count`, `latency_ms`, and `cost_usd`. Translation costs and judge costs are tracked separately.

The **Cost Dashboard** provides:
- **Cost Over Time** — Stacked area chart by step (translation, judge, sandbox, sweep)
- **Cost Breakdown** — Per-model table with total tokens, total cost, avg latency, call count
- **Model Efficiency** — Quality-per-dollar ranking

Cost is computed per-call: `cost_usd = (input_tokens / 1000 * price_per_1k_input) + (output_tokens / 1000 * price_per_1k_output)`. Model pricing is maintained in project configuration.

### PR Generation

When an optimization run produces a validated improvement:

1. Create a git branch: `prompt-optimization/{run_id}`
2. Write the new prompt file with incremented version number
3. Commit with a structured message including the run ID, improved dimensions, and quality deltas
4. Push and create a PR via the GitHub API
5. PR body contains the full `ComparisonReport` — per-dimension score changes, statistical significance, representative before/after examples

Judge TDD runs follow the same pattern, creating PRs for improved judge prompts with bug description, coded trace examples, detection rate, and broader validation results.

### CLI

The CLI provides full access to TPOT for engineers and CI/CD pipelines:

```bash
# Run quality assessment on recent traces
tpot judge --since 2026-03-18 --sample-rate 0.1 --language fr-ca

# Full automated optimization
tpot optimize \
  --language fr-ca,pt-br \
  --content-type text,vtt \
  --since 2026-03-12 \
  --max-iterations 5 \
  --auto-pr \
  --cost-cap 50.00

# Test a manual prompt change
tpot replay \
  --prompt-file ./my-improved-prompt.md \
  --prompt-type system_prompt \
  --language fr-ca \
  --sample-size 100

# Compare models
tpot sweep \
  --models sonnet-4.6,haiku-4.5 \
  --judge-model sonnet-4.6 \
  --quality-floor 3.5 \
  --sample-size 100

# Improve the judge for an escaped bug
tpot judge-tdd \
  --bug "Judge misses Japanese honorific register mismatches" \
  --category language_specific_rules \
  --failure-traces id1,id2,id3,id4,id5 \
  --passing-traces id6,id7,id8 \
  --auto-pr

# View cost breakdown
tpot costs --since 2026-03-01 --group-by model,step

# Generate a quality report
tpot report --since 2026-03-01 --format markdown --output report.md

# Check run status
tpot status --run-id <uuid>
```

Global options: `--api-url` (default http://localhost:8000), `--project` (project slug or ID).

### Multi-Project Support

A **Project** is the top-level container scoping all data and configuration. Every trace, judge result, annotation, and run belongs to exactly one project.

Projects enable:
- **Environment separation** — "Translation - Production" vs "Translation - QA"
- **System separation** — "Translation" vs "Content Classification" vs "Summarization"
- **Independent configuration** — Each project has its own judge prompt, dimensions, score range, quality floor, annotation taxonomy, and model pricing

The project selector in the UI header switches all views. The CLI `--project` flag scopes all commands.

---

## API Reference

The backend exposes 31 REST endpoints. Full interactive documentation is available at `/docs` (Swagger UI) when the server is running.

### Projects
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/projects` | Create project |
| GET | `/api/v1/projects` | List projects |
| GET | `/api/v1/projects/{id}` | Get project |
| PATCH | `/api/v1/projects/{id}` | Update project config |

### Traces
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/projects/{id}/traces` | Ingest trace |
| GET | `/api/v1/projects/{id}/traces` | Query traces |
| GET | `/api/v1/projects/{id}/traces/explore` | Explorer with judge + annotations |
| GET | `/api/v1/projects/{id}/traces/{tid}` | Get trace detail |

### Judge
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/projects/{id}/judge/batch` | Submit batch assessment (202) |
| POST | `/api/v1/projects/{id}/judge-results` | Create judge result |
| GET | `/api/v1/projects/{id}/judge-results` | Query results |
| GET | `/api/v1/projects/{id}/judge-results/{jid}` | Get result detail |

### Annotations
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/projects/{id}/annotations` | Create annotation |
| GET | `/api/v1/projects/{id}/annotations` | Query annotations |
| PATCH | `/api/v1/projects/{id}/annotations/{aid}` | Update annotation |
| DELETE | `/api/v1/projects/{id}/annotations/{aid}` | Delete annotation |

### Metrics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/projects/{id}/metrics` | Quality aggregations (group by dimension/language/content type) |
| GET | `/api/v1/projects/{id}/cost-metrics` | Cost/speed aggregations (group by model/step) |

### Optimization Runs
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/projects/{id}/optimization-runs` | Start run (202) |
| GET | `/api/v1/projects/{id}/optimization-runs` | List runs |
| GET | `/api/v1/projects/{id}/optimization-runs/{rid}` | Run detail with iterations |
| POST | `/api/v1/projects/{id}/optimization-runs/{rid}/approve` | Approve run |
| POST | `/api/v1/projects/{id}/optimization-runs/{rid}/reject` | Reject run |

### Model Sweeps
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/projects/{id}/model-sweeps` | Start sweep (202) |
| GET | `/api/v1/projects/{id}/model-sweeps/{sid}` | Sweep results |

### Judge TDD
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/projects/{id}/judge-tdd` | Start TDD run (202) |
| GET | `/api/v1/projects/{id}/judge-tdd/{tid}` | TDD run status |
| POST | `/api/v1/projects/{id}/traces/{tid}/code` | Code trace for TDD |

### Prompts
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/projects/{id}/prompts` | List prompt drafts |
| GET | `/api/v1/projects/{id}/prompts/{did}` | Get prompt content |

---

## Data Model

### Core Entities

```
Project (top-level container)
├── Trace (one per LLM call — production, sandbox, or sweep)
│   ├── JudgeResult (1:1 — 9-dimension scores)
│   └── Annotation[] (comments, labels, human scores)
├── OptimizationRun (prompt improvement cycle)
│   ├── IssueReport (detected quality problems)
│   └── PromptDraft[] (generated prompt versions)
├── ModelSweep (multi-model comparison)
└── JudgeTDDRun (judge improvement cycle)
```

### Unified Data Model

Following Braintrust's design principle: production traces and experiment traces share the same schema. A `source` field distinguishes them:

| Source | Meaning |
|--------|---------|
| `production` | Real translation from the production service |
| `sandbox` | Re-translation using a new prompt (same model) |
| `sweep` | Re-translation using a different model (same prompt) |

This means any production trace can become a test case, and the same judge/scorer works in every context.

### Three-Tier Scoring

| Tier | How | Cost |
|------|-----|------|
| **Deterministic** | Format validation, completeness checks, placeholder preservation | Zero (no LLM) |
| **LLM-as-Judge** | 9-dimension assessment prompt, configurable per project | Per-call Bedrock cost |
| **Human Annotation** | Structured scores via the annotation panel | Human time |

---

## Configuration

### Project Config

Each project stores its configuration as JSON:

```json
{
  "judge_prompt_path": "prompts/judge/assessment_v22.md",
  "judge_model_id": "anthropic.claude-sonnet-4-6-20250514-v1:0",
  "dimensions": [
    "translation_coverage", "accuracy_meaning",
    "compliance_legal_integrity", "dialect_consistency",
    "grammar", "sentence_flow_clarity",
    "consistency_across_translation", "cultural_relevance",
    "tone_formality"
  ],
  "score_range": { "min": 1, "max": 5, "na_allowed": true },
  "quality_floor": 3.5,
  "grouping_dimensions": ["target_language", "content_type"],
  "annotation_categories": [
    { "key": "dialect_error", "label": "Dialect Error", "color": "#e74c3c" },
    { "key": "glossary_violation", "label": "Glossary Violation", "color": "#e67e22" },
    { "key": "format_corruption", "label": "Format Corruption", "color": "#9b59b6" },
    { "key": "false_positive_judge", "label": "Judge False Positive", "color": "#3498db" },
    { "key": "false_negative_judge", "label": "Judge False Negative", "color": "#2ecc71" }
  ],
  "model_pricing": {
    "anthropic.claude-sonnet-4-6-20250514-v1:0": {
      "input_per_1k": 0.003, "output_per_1k": 0.015
    },
    "anthropic.claude-haiku-4-5-20251001-v1:0": {
      "input_per_1k": 0.0008, "output_per_1k": 0.004
    }
  },
  "target_repo": "CoorpAcademy/translated-language-service",
  "prompt_directory": "prompts/"
}
```

Dimensions, annotation categories, and model pricing are fully configurable per project. Adding a new dimension or quality label requires no code changes — just update the project config.

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend** | Python 3.13, FastAPI | Async REST API with auto-generated OpenAPI docs |
| **Database** | SQLite (aiosqlite) | Zero-ops for development. Alembic migrations enable PostgreSQL swap via connection string change. WAL mode enabled for concurrent reads. |
| **ORM** | SQLAlchemy 2.0 | Async support, mapped_column syntax, JSON column support |
| **Frontend** | React 19, TypeScript, Vite 8 | Type-safe SPA with hot module replacement |
| **Styling** | Tailwind CSS 4 | Utility-first styling with @tailwindcss/vite plugin |
| **Charts** | Recharts 3 | Dimension cards, heatmaps, scatter plots, bar charts |
| **State** | Zustand 5 (global), TanStack Query 5 (server) | Project context persistence + API data caching |
| **CLI** | Typer, Rich | Type-annotated commands with formatted tables and progress bars |
| **Statistics** | scipy | Wilcoxon signed-rank tests, Bonferroni correction |
| **LLM** | AWS Bedrock (Claude) | Translation, judge assessment, prompt improvement |
| **VCS** | GitHub API | Automated PR creation with comparison evidence |

---

## Project Structure

```
TPOT/
├── backend/
│   └── app/
│       ├── main.py              # FastAPI app with CORS, lifespan, router registration
│       ├── config.py            # pydantic-settings configuration
│       ├── database.py          # SQLAlchemy async engine + session
│       ├── models/              # 10 SQLAlchemy ORM models
│       ├── schemas/             # 11 Pydantic schema modules
│       ├── api/                 # 12 FastAPI route modules (31 endpoints)
│       ├── services/            # 10 business logic services
│       └── tasks/               # Async background task runner
├── frontend/
│   └── src/
│       ├── pages/               # 8 page components
│       ├── components/          # 20+ UI components across 8 directories
│       ├── api/                 # 8 API client modules
│       ├── hooks/               # 3 TanStack Query hook modules
│       ├── store/               # Zustand project store
│       └── types/               # Shared TypeScript interfaces
├── cli/
│   └── tpot_cli/
│       ├── commands/            # 8 CLI commands
│       └── formatters/          # Rich table + markdown formatters
├── scripts/
│   ├── dev.sh                   # Start backend + frontend
│   └── seed.py                  # Populate sample data
└── seed/
    ├── sample_traces.json       # 30 sample traces (10 languages, 5 content types)
    └── sample_judge_results.json # Judge results with realistic quality patterns
```
