"""LLM-driven prompt improvement — takes issues and produces a revised prompt draft."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from uuid import uuid4

from app.models.prompt_draft import PromptDraft
from app.services.bedrock_client import BedrockClient

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Meta-prompt for the improver LLM
# ---------------------------------------------------------------------------

_IMPROVER_SYSTEM = """\
You are an expert prompt engineer specialising in translation systems.
You will be given:
1. A current system/user prompt that drives a translation LLM.
2. An issue report listing quality problems with dimension scores and examples.
3. Guard-rail instructions you MUST follow.

Your task: revise the prompt to fix the identified issues while preserving all
guard-rail constraints.

Respond with a JSON object containing:
- "draft_content": the full revised prompt text
- "changes_made": array of {"section": str, "change": str} objects
- "rationale": short explanation of your reasoning
"""

_IMPROVER_USER_TEMPLATE = """\
## Current Prompt
```
{current_prompt}
```

## Issues
{issues_json}

## Guard Rails
- You MUST NOT remove any compliance rules present in the original prompt.
- You MUST NOT remove any never-translate lists or glossary entries.
- You MUST NOT change the output format specification.
- The following anchor strings MUST remain present verbatim:
{anchor_strings}

## Instructions
Revise the prompt to address the issues above. Focus on the highest-severity
issues first. Be specific in your modifications.
"""


async def improve_prompt(
    current_prompt: str,
    issue_report: dict,
    project_config: dict,
    bedrock: BedrockClient,
) -> PromptDraft:
    """Call the LLM with a meta-prompt to produce an improved prompt draft.

    Parameters
    ----------
    current_prompt:
        The full text of the prompt to improve.
    issue_report:
        Serialised issue report (must have ``issues`` key).
    project_config:
        Project config; may contain ``anchor_strings``, ``judge_model_id``,
        ``model_pricing``, ``prompt_type``, ``content_type``, ``base_version``,
        ``optimization_run_id``, ``iteration``, ``issue_report_id``.

    Returns
    -------
    PromptDraft
        A new (not yet persisted) ``PromptDraft`` ORM instance.
    """
    anchor_strings = project_config.get("anchor_strings", [])
    model_id = project_config.get(
        "improver_model_id",
        project_config.get("judge_model_id", "anthropic.claude-3-haiku-20240307-v1:0"),
    )

    issues_json = json.dumps(issue_report.get("issues", []), indent=2, default=str)
    anchors_text = "\n".join(f"  - `{a}`" for a in anchor_strings) if anchor_strings else "  (none specified)"

    user_text = _IMPROVER_USER_TEMPLATE.format(
        current_prompt=current_prompt,
        issues_json=issues_json,
        anchor_strings=anchors_text,
    )

    messages = [{"role": "user", "content": [{"text": user_text}]}]

    response = await bedrock.invoke(
        model_id=model_id,
        messages=messages,
        system=_IMPROVER_SYSTEM,
        max_tokens=8192,
    )

    # Parse LLM response
    response_text = response["text"]
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", response_text)
    if json_match:
        json_str = json_match.group(1).strip()
    else:
        json_str = response_text.strip()

    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError:
        logger.warning("Failed to parse improver response; using raw text as draft")
        parsed = {
            "draft_content": response_text,
            "changes_made": [{"section": "unknown", "change": "Could not parse structured response"}],
            "rationale": "Parse failure — raw LLM output used as draft.",
        }

    draft_content = parsed.get("draft_content", response_text)
    changes_made = parsed.get("changes_made", [])
    rationale = parsed.get("rationale", "")

    # Verify guard rails
    if anchor_strings and not verify_guard_rails(current_prompt, draft_content, anchor_strings):
        logger.warning("Guard-rail check FAILED — anchor strings missing from draft")
        rationale += " [WARNING: guard-rail anchor strings may be missing]"

    draft = PromptDraft(
        draft_id=str(uuid4()),
        created_at=datetime.utcnow(),
        iteration=project_config.get("iteration", 1),
        optimization_run_id=project_config.get("optimization_run_id", ""),
        issue_report_id=project_config.get("issue_report_id"),
        prompt_type=project_config.get("prompt_type", "system_prompt"),
        content_type=project_config.get("content_type", "text"),
        base_version=project_config.get("base_version", "unknown"),
        draft_content=draft_content,
        changes_made=changes_made,
        rationale=rationale,
    )

    return draft


def verify_guard_rails(
    original: str,
    draft: str,
    anchor_strings: list[str],
) -> bool:
    """Check that all anchor strings from the original are still present in the draft.

    Returns ``True`` if all anchors are found, ``False`` otherwise.
    """
    for anchor in anchor_strings:
        if anchor not in draft:
            logger.warning("Anchor string missing from draft: %r", anchor)
            return False
    return True
