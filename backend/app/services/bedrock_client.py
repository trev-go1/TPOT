"""AWS Bedrock wrapper with optional boto3 dependency and mock client for dev."""

from __future__ import annotations

import logging
import time
from typing import Any

logger = logging.getLogger(__name__)

# Try to import boto3; fall back gracefully so dev environments still work.
try:
    import boto3  # type: ignore[import-untyped]

    _HAS_BOTO3 = True
except ImportError:
    _HAS_BOTO3 = False


class BedrockClient:
    """Thin async wrapper around the Bedrock ``converse`` API.

    If *boto3* is not installed the ``invoke`` method raises
    ``NotImplementedError`` so callers get an explicit signal rather than
    a confusing import error.
    """

    def __init__(self, region: str) -> None:
        self.region = region
        self._client: Any = None
        if _HAS_BOTO3:
            self._client = boto3.client("bedrock-runtime", region_name=region)

    async def invoke(
        self,
        model_id: str,
        messages: list[dict],
        system: str = "",
        max_tokens: int = 4096,
        temperature: float = 0,
    ) -> dict:
        """Call Bedrock's ``converse`` API and return a normalised result.

        Returns
        -------
        dict
            ``{"text": str, "input_tokens": int, "output_tokens": int, "latency_ms": int}``
        """
        if self._client is None:
            raise NotImplementedError(
                "boto3 is not installed — cannot invoke Bedrock. "
                "Install boto3 or use MockBedrockClient for development."
            )

        # Build the converse request
        converse_kwargs: dict[str, Any] = {
            "modelId": model_id,
            "messages": messages,
            "inferenceConfig": {
                "maxTokens": max_tokens,
                "temperature": temperature,
            },
        }
        if system:
            converse_kwargs["system"] = [{"text": system}]

        start = time.perf_counter()
        # boto3 is synchronous; run in the default executor so we don't block
        # the event loop.
        import asyncio

        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(
            None, lambda: self._client.converse(**converse_kwargs)
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        # Extract text from response
        output_message = response.get("output", {}).get("message", {})
        text_parts = [
            block.get("text", "")
            for block in output_message.get("content", [])
            if "text" in block
        ]
        text = "\n".join(text_parts)

        usage = response.get("usage", {})
        return {
            "text": text,
            "input_tokens": usage.get("inputTokens", 0),
            "output_tokens": usage.get("outputTokens", 0),
            "latency_ms": latency_ms,
        }

    @staticmethod
    def calculate_cost(
        model_id: str,
        input_tokens: int,
        output_tokens: int,
        pricing: dict,
    ) -> float:
        """Compute USD cost from a pricing config.

        Parameters
        ----------
        model_id:
            The Bedrock model identifier (must be a key in *pricing*).
        input_tokens:
            Number of input tokens consumed.
        output_tokens:
            Number of output tokens generated.
        pricing:
            Mapping of ``model_id`` to ``{"input_per_1k": float, "output_per_1k": float}``.
        """
        model_pricing = pricing.get(model_id)
        if model_pricing is None:
            logger.warning("No pricing entry for model %s — returning 0.0", model_id)
            return 0.0

        input_cost = (input_tokens / 1000) * model_pricing.get("input_per_1k", 0)
        output_cost = (output_tokens / 1000) * model_pricing.get("output_per_1k", 0)
        return round(input_cost + output_cost, 6)


class MockBedrockClient(BedrockClient):
    """Drop-in replacement for development and testing.

    Returns synthetic responses so the full pipeline can be exercised
    without AWS credentials.
    """

    def __init__(self, region: str = "us-east-1") -> None:
        # Deliberately skip the parent __init__ so no boto3 client is created.
        self.region = region
        self._client = None

    async def invoke(
        self,
        model_id: str,
        messages: list[dict],
        system: str = "",
        max_tokens: int = 4096,
        temperature: float = 0,
    ) -> dict:
        """Return a deterministic mock response."""
        logger.info(
            "MockBedrockClient.invoke called for model=%s messages=%d",
            model_id,
            len(messages),
        )
        mock_text = (
            '{"accuracy": {"score": 4, "label": "good", "why": "Mock response"}, '
            '"fluency": {"score": 4, "label": "good", "why": "Mock response"}, '
            '"completeness": {"score": 5, "label": "excellent", "why": "Mock response"}, '
            '"overall_numeric_score": 4.3, '
            '"pass": true}'
        )
        return {
            "text": mock_text,
            "input_tokens": 150,
            "output_tokens": 80,
            "latency_ms": 42,
        }
