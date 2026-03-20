"""Issue detection — groups judge results and flags quality problems.

Implements PRD Section 8 algorithm:
1. Group judge results by (target_language, content_type, dimension)
2. Compute mean, distribution, count per group
3. Flag groups where mean < quality_floor OR > 20% scores are 1-2
4. Get 5 representative low-scoring traces per flagged group
5. Rank by severity x frequency
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.issue_report import IssueReport
from app.models.judge_result import JudgeResult
from app.models.trace import Trace

logger = logging.getLogger(__name__)


def _severity_label(mean_score: float, low_score_ratio: float) -> str:
    """Map mean score and low-score ratio to a severity label."""
    if mean_score < 2.5 or low_score_ratio > 0.40:
        return "high"
    if mean_score < 3.5 or low_score_ratio > 0.20:
        return "medium"
    return "low"


def _severity_rank(severity: str) -> int:
    """Numeric rank for sorting (higher = more severe)."""
    return {"high": 3, "medium": 2, "low": 1}.get(severity, 0)


async def identify_issues(
    db: AsyncSession,
    project_id: str,
    filters: dict,
    project_config: dict,
) -> IssueReport:
    """Analyse judge results and return a persisted ``IssueReport``.

    Parameters
    ----------
    filters:
        Optional keys: ``languages``, ``content_types``, ``date_range`` (``from``/``to``).
    project_config:
        Must contain at least ``dimensions``, ``quality_floor``.
    """
    quality_floor = project_config.get("quality_floor", 3.5)
    dimensions = project_config.get("dimensions", ["accuracy", "fluency", "completeness"])

    # --- 1. Query judge results ------------------------------------------
    stmt = (
        select(JudgeResult)
        .where(JudgeResult.project_id == project_id)
        .options(selectinload(JudgeResult.trace))
    )

    languages = filters.get("languages")
    if languages:
        stmt = stmt.where(JudgeResult.target_language.in_(languages))
    content_types = filters.get("content_types")
    if content_types:
        stmt = stmt.where(JudgeResult.content_type.in_(content_types))
    date_range = filters.get("date_range")
    if date_range:
        if date_range.get("from"):
            stmt = stmt.where(JudgeResult.timestamp >= date_range["from"])
        if date_range.get("to"):
            stmt = stmt.where(JudgeResult.timestamp <= date_range["to"])

    result = await db.execute(stmt)
    judge_results = list(result.scalars().all())

    if not judge_results:
        logger.info("identify_issues: no judge results found for project %s", project_id)
        report = IssueReport(
            issue_report_id=str(uuid4()),
            project_id=project_id,
            created_at=datetime.utcnow(),
            trace_date_range=date_range or {"from": None, "to": None},
            total_traces_analyzed=0,
            issues=[],
        )
        db.add(report)
        await db.flush()
        return report

    # --- 2. Group by (target_language, content_type, dimension) ----------
    # groups[key] = list of (score, judge_result)
    GroupKey = tuple[str, str, str]  # (target_language, content_type, dimension)
    groups: dict[GroupKey, list[tuple[int | str, JudgeResult]]] = defaultdict(list)

    for jr in judge_results:
        scores = jr.scores or {}
        for dim in dimensions:
            dim_data = scores.get(dim, {})
            raw_score = dim_data.get("score", "NA") if isinstance(dim_data, dict) else "NA"
            groups[(jr.target_language, jr.content_type, dim)].append((raw_score, jr))

    # --- 3. Compute stats and flag groups --------------------------------
    issues: list[dict] = []

    for (lang, ctype, dim), entries in groups.items():
        numeric_scores = [
            s for s, _ in entries if isinstance(s, (int, float)) and s != "NA"
        ]
        if not numeric_scores:
            continue

        count = len(numeric_scores)
        mean = sum(numeric_scores) / count

        # Distribution
        distribution: dict[int, int] = defaultdict(int)
        for s in numeric_scores:
            distribution[int(s)] += 1

        low_count = distribution.get(1, 0) + distribution.get(2, 0)
        low_ratio = low_count / count if count > 0 else 0.0

        # Flag check
        if mean >= quality_floor and low_ratio <= 0.20:
            continue  # healthy group

        severity = _severity_label(mean, low_ratio)

        # --- 4. Representative low-scoring examples ----------------------
        low_entries = sorted(
            [(s, jr) for s, jr in entries if isinstance(s, (int, float)) and s <= 2],
            key=lambda x: x[0],
        )[:5]

        examples = []
        for score, jr in low_entries:
            trace = jr.trace
            dim_data = (jr.scores or {}).get(dim, {})
            examples.append(
                {
                    "trace_id": jr.trace_id,
                    "source_snippet": (trace.source_text[:200] if trace else ""),
                    "translated_snippet": (trace.translated_text[:200] if trace else ""),
                    "judge_score": int(score),
                    "judge_why": dim_data.get("why", "") if isinstance(dim_data, dict) else "",
                }
            )

        issue = {
            "issue_id": str(uuid4()),
            "severity": severity,
            "frequency": round(low_ratio, 3),
            "dimension": dim,
            "affected_languages": [lang],
            "affected_content_types": [ctype],
            "description": (
                f"Dimension '{dim}' for {lang}/{ctype}: "
                f"mean={mean:.2f}, {low_ratio:.0%} of scores are 1-2 "
                f"(n={count})"
            ),
            "representative_examples": examples,
            "suggested_prompt_area": "system_prompt",
            "current_prompt_version": {},
        }
        issues.append(issue)

    # --- 5. Rank by severity x frequency ---------------------------------
    issues.sort(
        key=lambda i: (_severity_rank(i["severity"]), i["frequency"]),
        reverse=True,
    )

    # Determine date range from actual data
    timestamps = [jr.timestamp for jr in judge_results if jr.timestamp]
    actual_range = {
        "from": min(timestamps).isoformat() if timestamps else None,
        "to": max(timestamps).isoformat() if timestamps else None,
    }

    report = IssueReport(
        issue_report_id=str(uuid4()),
        project_id=project_id,
        created_at=datetime.utcnow(),
        trace_date_range=date_range or actual_range,
        total_traces_analyzed=len(judge_results),
        issues=issues,
    )
    db.add(report)
    await db.flush()

    logger.info(
        "identify_issues: project=%s issues=%d traces_analyzed=%d",
        project_id,
        len(issues),
        len(judge_results),
    )
    return report
