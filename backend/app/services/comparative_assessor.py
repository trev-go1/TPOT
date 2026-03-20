"""Statistical comparison of production vs sandbox judge results.

Implements PRD Section 10b:
- Wilcoxon signed-rank test per dimension
- Bonferroni correction
- Cohen's d effect size
- Per-language and per-content-type breakdowns
- Decision logic: improved / plateau / regressed
"""

from __future__ import annotations

import logging
import math
from collections import defaultdict
from uuid import uuid4

from app.models.judge_result import JudgeResult

logger = logging.getLogger(__name__)

# Try scipy; fall back to a stub if not installed.
try:
    from scipy.stats import wilcoxon as _wilcoxon  # type: ignore[import-untyped]

    _HAS_SCIPY = True
except ImportError:
    _HAS_SCIPY = False


def _wilcoxon_test(x: list[float], y: list[float]) -> tuple[float, float]:
    """Run Wilcoxon signed-rank test, returning (statistic, p_value).

    Falls back to a naive difference test when scipy is not available.
    """
    if _HAS_SCIPY:
        # wilcoxon requires len >= 10 and non-zero differences
        diffs = [a - b for a, b in zip(x, y) if a != b]
        if len(diffs) < 10:
            return 0.0, 1.0  # insufficient data
        stat, p = _wilcoxon(
            [a for a, b in zip(x, y) if a != b],
            [b for a, b in zip(x, y) if a != b],
        )
        return float(stat), float(p)
    else:
        # Simple fallback: paired t-like heuristic (not rigorous)
        diffs = [a - b for a, b in zip(x, y)]
        if not diffs:
            return 0.0, 1.0
        mean_diff = sum(diffs) / len(diffs)
        # Rough p approximation: 1.0 means "not significant"
        return abs(mean_diff), 1.0


def _cohens_d(x: list[float], y: list[float]) -> float:
    """Compute Cohen's d effect size for paired samples."""
    diffs = [a - b for a, b in zip(x, y)]
    if not diffs:
        return 0.0
    mean_diff = sum(diffs) / len(diffs)
    variance = sum((d - mean_diff) ** 2 for d in diffs) / max(len(diffs) - 1, 1)
    sd = math.sqrt(variance) if variance > 0 else 1e-9
    return mean_diff / sd


def _extract_dimension_scores(
    results: list[JudgeResult],
    dimension: str,
) -> dict[str, float]:
    """Extract numeric scores for a dimension keyed by trace_id."""
    out: dict[str, float] = {}
    for jr in results:
        scores = jr.scores or {}
        dim_data = scores.get(dimension, {})
        if isinstance(dim_data, dict):
            raw = dim_data.get("score", "NA")
        else:
            raw = "NA"
        if isinstance(raw, (int, float)) and raw != "NA":
            out[jr.trace_id] = float(raw)
    return out


def compare(
    production_results: list[JudgeResult],
    sandbox_results: list[JudgeResult],
    dimensions: list[str],
    significance_threshold: float = 0.05,
) -> dict:
    """Compare production and sandbox results statistically.

    Returns a ``ComparisonReport`` dict with:
    - ``comparison_id``
    - ``overall_decision``: ``"improved"`` | ``"plateau"`` | ``"regressed"``
    - ``dimension_results``: per-dimension stats
    - ``language_breakdowns``: per-language analysis
    - ``content_type_breakdowns``: per-content-type analysis
    """
    comparison_id = str(uuid4())

    # Build trace_id -> JudgeResult maps
    prod_by_trace: dict[str, JudgeResult] = {}
    for jr in production_results:
        prod_by_trace[jr.trace_id] = jr

    sandbox_by_trace: dict[str, JudgeResult] = {}
    for jr in sandbox_results:
        # Sandbox traces share request_id with their production counterpart
        # but have different trace_ids. We pair by ordering.
        sandbox_by_trace[jr.trace_id] = jr

    # Pair results: sandbox traces should map to their production originals
    # via the same request_id or positional pairing.
    # For now, use positional pairing (caller must supply matched lists).
    paired_prod = production_results[: min(len(production_results), len(sandbox_results))]
    paired_sandbox = sandbox_results[: min(len(production_results), len(sandbox_results))]

    n_pairs = len(paired_prod)
    num_dimensions = len(dimensions)
    bonferroni_factor = max(num_dimensions, 1)

    dimension_results: list[dict] = []
    improved_count = 0
    regressed_count = 0

    for dim in dimensions:
        prod_scores = []
        sandbox_scores = []
        for p_jr, s_jr in zip(paired_prod, paired_sandbox):
            p_data = (p_jr.scores or {}).get(dim, {})
            s_data = (s_jr.scores or {}).get(dim, {})
            p_score = p_data.get("score", "NA") if isinstance(p_data, dict) else "NA"
            s_score = s_data.get("score", "NA") if isinstance(s_data, dict) else "NA"
            if (
                isinstance(p_score, (int, float))
                and isinstance(s_score, (int, float))
                and p_score != "NA"
                and s_score != "NA"
            ):
                prod_scores.append(float(p_score))
                sandbox_scores.append(float(s_score))

        if not prod_scores:
            dimension_results.append(
                {
                    "dimension": dim,
                    "n_pairs": 0,
                    "prod_mean": 0.0,
                    "sandbox_mean": 0.0,
                    "statistic": 0.0,
                    "p_value": 1.0,
                    "p_value_corrected": 1.0,
                    "cohens_d": 0.0,
                    "decision": "plateau",
                }
            )
            continue

        prod_mean = sum(prod_scores) / len(prod_scores)
        sandbox_mean = sum(sandbox_scores) / len(sandbox_scores)

        stat, p_value = _wilcoxon_test(sandbox_scores, prod_scores)
        p_corrected = min(p_value * bonferroni_factor, 1.0)
        effect_size = _cohens_d(sandbox_scores, prod_scores)

        # Decision logic
        if p_corrected < significance_threshold and effect_size > 0.2:
            decision = "improved"
            improved_count += 1
        elif p_corrected < significance_threshold and effect_size < -0.2:
            decision = "regressed"
            regressed_count += 1
        else:
            decision = "plateau"

        dimension_results.append(
            {
                "dimension": dim,
                "n_pairs": len(prod_scores),
                "prod_mean": round(prod_mean, 3),
                "sandbox_mean": round(sandbox_mean, 3),
                "statistic": round(stat, 4),
                "p_value": round(p_value, 6),
                "p_value_corrected": round(p_corrected, 6),
                "cohens_d": round(effect_size, 4),
                "decision": decision,
            }
        )

    # --- Per-language breakdown -------------------------------------------
    lang_groups: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: {"prod": [], "sandbox": []}
    )
    for p_jr, s_jr in zip(paired_prod, paired_sandbox):
        lang = p_jr.target_language
        lang_groups[lang]["prod"].append(p_jr.overall_numeric_score)
        lang_groups[lang]["sandbox"].append(s_jr.overall_numeric_score)

    language_breakdowns: list[dict] = []
    for lang, scores in lang_groups.items():
        p_mean = sum(scores["prod"]) / len(scores["prod"]) if scores["prod"] else 0
        s_mean = sum(scores["sandbox"]) / len(scores["sandbox"]) if scores["sandbox"] else 0
        language_breakdowns.append(
            {
                "language": lang,
                "n_pairs": len(scores["prod"]),
                "prod_mean": round(p_mean, 3),
                "sandbox_mean": round(s_mean, 3),
                "delta": round(s_mean - p_mean, 3),
            }
        )

    # --- Per-content-type breakdown ---------------------------------------
    ct_groups: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: {"prod": [], "sandbox": []}
    )
    for p_jr, s_jr in zip(paired_prod, paired_sandbox):
        ct = p_jr.content_type
        ct_groups[ct]["prod"].append(p_jr.overall_numeric_score)
        ct_groups[ct]["sandbox"].append(s_jr.overall_numeric_score)

    content_type_breakdowns: list[dict] = []
    for ct, scores in ct_groups.items():
        p_mean = sum(scores["prod"]) / len(scores["prod"]) if scores["prod"] else 0
        s_mean = sum(scores["sandbox"]) / len(scores["sandbox"]) if scores["sandbox"] else 0
        content_type_breakdowns.append(
            {
                "content_type": ct,
                "n_pairs": len(scores["prod"]),
                "prod_mean": round(p_mean, 3),
                "sandbox_mean": round(s_mean, 3),
                "delta": round(s_mean - p_mean, 3),
            }
        )

    # --- Overall decision -------------------------------------------------
    if regressed_count > 0:
        overall_decision = "regressed"
    elif improved_count > 0:
        overall_decision = "improved"
    else:
        overall_decision = "plateau"

    return {
        "comparison_id": comparison_id,
        "n_pairs": n_pairs,
        "overall_decision": overall_decision,
        "dimension_results": dimension_results,
        "language_breakdowns": language_breakdowns,
        "content_type_breakdowns": content_type_breakdowns,
    }
