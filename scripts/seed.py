#!/usr/bin/env python3
"""Seed TPOT with sample traces and judge results for development/demo.

Usage:
    python scripts/seed.py

Requires the backend to be running at http://localhost:8000.
"""

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import httpx

BASE_URL = "http://localhost:8000"
API = f"{BASE_URL}/api/v1"
SEED_DIR = Path(__file__).resolve().parent.parent / "seed"

# ── Project configuration (from PRD) ─────────────────────────────────────────

PROJECT_PAYLOAD = {
    "name": "Translation - Production",
    "slug": "translation-production",
    "description": "Production translation quality monitoring for translated-language-service",
    "environment": "production",
    "system": {
        "name": "translated-language-service",
        "repo_url": "https://github.com/CoorpAcademy/translated-language-service",
        "operation_type": "translation",
    },
    "config": {
        "judge_prompt_path": "prompts/judge/assessment_v22.md",
        "judge_model_id": "anthropic.claude-sonnet-4-6-20250514-v1:0",
        "dimensions": [
            "translation_coverage",
            "accuracy_meaning",
            "compliance_legal_integrity",
            "dialect_consistency",
            "grammar",
            "sentence_flow_clarity",
            "consistency_across_translation",
            "cultural_relevance",
            "tone_formality",
        ],
        "score_range": {"min": 1, "max": 5, "na_allowed": True},
        "quality_floor": 3.5,
        "grouping_dimensions": ["target_language", "content_type"],
        "annotation_categories": [
            {"key": "dialect_error", "label": "Dialect Error", "color": "#e74c3c"},
            {"key": "glossary_violation", "label": "Glossary Violation", "color": "#e67e22"},
            {"key": "format_corruption", "label": "Format Corruption", "color": "#9b59b6"},
            {"key": "false_positive_judge", "label": "Judge False Positive", "color": "#3498db"},
            {"key": "false_negative_judge", "label": "Judge False Negative", "color": "#2ecc71"},
            {"key": "compliance_issue", "label": "Compliance Issue", "color": "#e74c3c"},
            {"key": "tone_mismatch", "label": "Tone Mismatch", "color": "#f39c12"},
        ],
        "model_pricing": {
            "anthropic.claude-sonnet-4-6-20250514-v1:0": {
                "input_per_1k": 0.003,
                "output_per_1k": 0.015,
            },
            "anthropic.claude-haiku-4-5-20251001-v1:0": {
                "input_per_1k": 0.0008,
                "output_per_1k": 0.004,
            },
        },
        "target_repo": "CoorpAcademy/translated-language-service",
        "prompt_directory": "prompts/",
    },
}


def _compute_overall_score(scores: dict) -> float:
    """Compute the mean of numeric scores (excluding NA)."""
    numeric = [s["score"] for s in scores.values() if isinstance(s["score"], int)]
    return round(sum(numeric) / len(numeric), 2) if numeric else 0.0


def _compute_failing(scores: dict, floor: float = 3.5) -> list[str]:
    """Return dimension names that fall below the quality floor."""
    return [
        dim
        for dim, s in scores.items()
        if isinstance(s["score"], int) and s["score"] < floor
    ]


async def main() -> None:
    print("=" * 60)
    print("  TPOT Seed Script")
    print("=" * 60)
    print()

    # ── 1. Health check ───────────────────────────────────────────────────────
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.get(f"{BASE_URL}/health")
            resp.raise_for_status()
            print("[ok] Backend is healthy")
        except httpx.ConnectError:
            print("[error] Cannot connect to backend at", BASE_URL)
            print("        Start the backend first: uvicorn app.main:app --reload --port 8000")
            sys.exit(1)

        # ── 2. Create or find the project ─────────────────────────────────────
        print()
        print("--- Creating project ---")

        # Check if project already exists (by slug)
        resp = await client.get(f"{API}/projects")
        resp.raise_for_status()
        existing = resp.json().get("projects", [])
        project_id = None
        for p in existing:
            if p["slug"] == PROJECT_PAYLOAD["slug"]:
                project_id = p["id"]
                print(f"[skip] Project '{p['name']}' already exists (id={project_id})")
                break

        if project_id is None:
            resp = await client.post(f"{API}/projects", json=PROJECT_PAYLOAD)
            if resp.status_code == 409:
                # Slug collision — fetch existing
                resp2 = await client.get(f"{API}/projects")
                for p in resp2.json().get("projects", []):
                    if p["slug"] == PROJECT_PAYLOAD["slug"]:
                        project_id = p["id"]
                        break
                print(f"[skip] Project already exists (id={project_id})")
            else:
                resp.raise_for_status()
                project_id = resp.json()["id"]
                print(f"[created] Project '{PROJECT_PAYLOAD['name']}' (id={project_id})")

        # ── 3. Load sample data ───────────────────────────────────────────────
        print()
        print("--- Loading seed data ---")

        traces_file = SEED_DIR / "sample_traces.json"
        judge_file = SEED_DIR / "sample_judge_results.json"

        with open(traces_file) as f:
            sample_traces = json.load(f)
        with open(judge_file) as f:
            sample_judge_results = json.load(f)

        print(f"[loaded] {len(sample_traces)} traces from {traces_file.name}")
        print(f"[loaded] {len(sample_judge_results)} judge results from {judge_file.name}")

        # ── 4. Check existing trace count ─────────────────────────────────────
        resp = await client.get(
            f"{API}/projects/{project_id}/traces",
            params={"limit": 1},
        )
        resp.raise_for_status()
        existing_count = resp.json().get("total", 0)
        if existing_count > 0:
            print(f"\n[skip] Project already has {existing_count} traces. Skipping trace ingestion.")
            print("       Delete tpot.db and restart to re-seed from scratch.")
            _print_summary(len(sample_traces), len(sample_judge_results), skipped=True)
            return

        # ── 5. Ingest traces ──────────────────────────────────────────────────
        print()
        print("--- Ingesting traces ---")

        trace_ids = []
        for i, trace in enumerate(sample_traces):
            resp = await client.post(
                f"{API}/projects/{project_id}/traces",
                json=trace,
            )
            resp.raise_for_status()
            trace_id = resp.json()["trace_id"]
            trace_ids.append(trace_id)
            lang = trace["target_language"]
            ctype = trace["content_type"]
            print(f"  [{i+1:2d}/{len(sample_traces)}] {lang:<6s} {ctype:<8s} -> {trace_id[:12]}...")

        print(f"\n[done] Ingested {len(trace_ids)} traces")

        # ── 6. Ingest judge results via API ──────────────────────────────────
        print()
        print("--- Ingesting judge results ---")

        judge_count = 0
        for jr in sample_judge_results:
            trace_idx = jr["trace_index"]
            if trace_idx >= len(trace_ids):
                print(f"  [warn] trace_index {trace_idx} out of range, skipping")
                continue

            trace_id = trace_ids[trace_idx]
            source_trace = sample_traces[trace_idx]
            scores = jr["scores"]
            overall = _compute_overall_score(scores)
            failing = _compute_failing(scores)
            is_pass = len(failing) == 0 and overall >= 3.5

            payload = {
                "trace_id": trace_id,
                "assessment_prompt_version": jr["assessment_prompt_version"],
                "judge_model_id": jr["judge_model_id"],
                "judge_input_token_count": jr.get("judge_input_token_count"),
                "judge_output_token_count": jr.get("judge_output_token_count"),
                "judge_latency_ms": jr.get("judge_latency_ms"),
                "judge_cost_usd": jr.get("judge_cost_usd"),
                "scores": scores,
                "overall_numeric_score": overall,
                "pass_result": is_pass,
                "failing_dimensions": failing,
                "source_language": source_trace["source_language"],
                "target_language": source_trace["target_language"],
                "content_type": source_trace["content_type"],
                "system_prompt_version": source_trace.get("system_prompt_version"),
                "user_prompt_version": source_trace.get("user_prompt_version"),
            }

            resp = await client.post(
                f"{API}/projects/{project_id}/judge-results",
                json=payload,
            )
            resp.raise_for_status()
            judge_count += 1

            lang = source_trace["target_language"]
            ctype = source_trace["content_type"]
            status = "PASS" if is_pass else "FAIL"
            print(
                f"  [{judge_count:2d}/{len(sample_judge_results)}] "
                f"{lang:<6s} {ctype:<8s} score={overall:.2f} [{status}]"
            )

        print(f"\n[done] Ingested {judge_count} judge results")

        # ── 7. Summary ────────────────────────────────────────────────────────
        _print_summary(len(trace_ids), judge_count, skipped=False)


def _print_summary(trace_count: int, judge_count: int, skipped: bool = False) -> None:
    """Print a summary of the seed operation."""
    print()
    print("=" * 60)
    print("  Seed Summary")
    print("=" * 60)
    if skipped:
        print(f"  Traces:        {trace_count} (skipped, already exist)")
        print(f"  Judge results: {judge_count} (skipped)")
    else:
        print(f"  Traces:        {trace_count}")
        print(f"  Judge results: {judge_count}")
    print(f"  Project:       {PROJECT_PAYLOAD['name']}")
    print()
    print("  Dashboard:     http://localhost:5173")
    print("  API Docs:      http://localhost:8000/docs")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
