"""Platform entity — top-level governance domain object.

The Platform is the singleton root of the 3-level model (ADR-001).
It represents global governance and is the authority that governs
all Studios and, transitively, all Companies.

There is exactly one Platform instance per deployment.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from domain.value_objects import PlatformId


@dataclass(frozen=True)
class Platform:
    """Root domain entity for global governance.

    Attributes
    ----------
    platform_id:
        Unique identifier of this Platform deployment.
    name:
        Human-readable name of the platform product.
    created_at:
        UTC timestamp of when the platform was initialised.
    """

    platform_id: PlatformId
    name: str
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
