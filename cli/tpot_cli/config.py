"""TPOT CLI configuration.

Reads configuration from environment variables with sensible defaults.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class TpotConfig:
    """Configuration for the TPOT CLI.

    Values are resolved in this order:
    1. Explicit overrides (e.g. --api-url flag)
    2. Environment variables
    3. Built-in defaults
    """

    api_url: str = field(
        default_factory=lambda: os.environ.get("TPOT_API_URL", "http://localhost:8000")
    )
    project: str = field(
        default_factory=lambda: os.environ.get("TPOT_PROJECT", "default")
    )

    def with_overrides(
        self,
        api_url: str | None = None,
        project: str | None = None,
    ) -> TpotConfig:
        """Return a new config with the given overrides applied."""
        return TpotConfig(
            api_url=api_url or self.api_url,
            project=project or self.project,
        )


def load_config(
    api_url: str | None = None,
    project: str | None = None,
) -> TpotConfig:
    """Load configuration, applying any CLI-level overrides."""
    base = TpotConfig()
    return base.with_overrides(api_url=api_url, project=project)
