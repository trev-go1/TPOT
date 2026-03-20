"""Sandbox trace replay — re-runs traces with a new prompt draft."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trace import Trace
from app.services.bedrock_client import BedrockClient

logger = logging.getLogger(__name__)


async def replay_traces(
    db: AsyncSession,
    traces: list[Trace],
    prompt_draft: dict,
    project_config: dict,
    bedrock: BedrockClient,
    optimization_run_id: str,
) -> list[str]:
    """Re-run each trace with the new prompt and store as sandbox traces.

    Parameters
    ----------
    traces:
        Production traces to replay.
    prompt_draft:
        Dict with at least ``draft_content`` (the new prompt) and ``draft_id``.
    project_config:
        Project config with model settings.
    bedrock:
        Bedrock client for LLM calls.
    optimization_run_id:
        Links sandbox traces back to the optimization run.

    Returns
    -------
    list[str]
        Trace IDs of the newly created sandbox traces.
    """
    model_id = project_config.get(
        "translation_model_id",
        project_config.get("judge_model_id", "anthropic.claude-3-haiku-20240307-v1:0"),
    )
    draft_content = prompt_draft.get("draft_content", "")
    draft_id = prompt_draft.get("draft_id", "")
    pricing = project_config.get("model_pricing", {})
    max_concurrency = project_config.get("replay_concurrency", 5)

    semaphore = asyncio.Semaphore(max_concurrency)
    sandbox_trace_ids: list[str] = []

    async def _replay_one(trace: Trace) -> str | None:
        async with semaphore:
            try:
                # Build the translation request using the new prompt
                messages = [
                    {
                        "role": "user",
                        "content": [
                            {
                                "text": (
                                    f"Translate the following {trace.content_type} "
                                    f"from {trace.source_language} to {trace.target_language}:\n\n"
                                    f"{trace.source_text}"
                                )
                            }
                        ],
                    }
                ]

                response = await bedrock.invoke(
                    model_id=model_id,
                    messages=messages,
                    system=draft_content,
                )

                cost = BedrockClient.calculate_cost(
                    model_id,
                    response["input_tokens"],
                    response["output_tokens"],
                    pricing,
                )

                sandbox_trace_id = str(uuid4())
                sandbox_trace = Trace(
                    trace_id=sandbox_trace_id,
                    project_id=trace.project_id,
                    timestamp=datetime.utcnow(),
                    request_id=trace.request_id,
                    source="sandbox",
                    source_text=trace.source_text,
                    source_language=trace.source_language,
                    target_language=trace.target_language,
                    content_type=trace.content_type,
                    system_prompt_version=prompt_draft.get("base_version"),
                    user_prompt_version=trace.user_prompt_version,
                    system_prompt_hash=None,
                    user_prompt_hash=None,
                    model_id=model_id,
                    model_parameters=trace.model_parameters,
                    translated_text=response["text"],
                    content_provider=trace.content_provider,
                    lo_id=trace.lo_id,
                    input_token_count=response["input_tokens"],
                    output_token_count=response["output_tokens"],
                    latency_ms=response["latency_ms"],
                    cost_usd=cost,
                    prompt_modules=None,
                    optimization_run_id=optimization_run_id,
                    draft_id=draft_id,
                )

                db.add(sandbox_trace)
                return sandbox_trace_id

            except Exception:
                logger.exception(
                    "Failed to replay trace %s", trace.trace_id
                )
                return None

    tasks = [_replay_one(t) for t in traces]
    results = await asyncio.gather(*tasks)

    for tid in results:
        if tid is not None:
            sandbox_trace_ids.append(tid)

    await db.flush()

    logger.info(
        "replay_traces: optimization_run=%s replayed=%d/%d",
        optimization_run_id,
        len(sandbox_trace_ids),
        len(traces),
    )
    return sandbox_trace_ids
