"""Studio entity — Tenant-level domain object.

A Studio is the billing anchor and management unit of the 3-level model
(ADR-001).  It always belongs to the Platform and is the required parent
of every Company — no orphan companies are allowed.

Two studio types are supported (ADR-002):

* STUDIO_PROVIDER — manages one or more Companies.
* STUDIO_SELF     — self-managed; has exactly one active Company.

The Studio is archived (not deleted) when a STUDIO_SELF delegates its
Company to a provider studio (ADR-007).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from domain.value_objects import PlatformId, StudioId, StudioStatus, StudioType


@dataclass(frozen=True)
class Studio:
    """Tenant-level entity; billing anchor for all its Companies.

    Attributes
    ----------
    studio_id:
        Unique identifier of this Studio.
    platform_id:
        The Platform this Studio belongs to.
    name:
        Human-readable name of the Studio / organisation.
    studio_type:
        STUDIO_PROVIDER or STUDIO_SELF (ADR-002).
        STUDIO_SELF enforces a strict 1:1 constraint with its Company —
        this constraint is enforced at the application layer, not here.
    status:
        ACTIVE (normal) or ARCHIVED (after delegation — ADR-007).
    created_at:
        UTC timestamp of when the Studio was created.

    Notes
    -----
    Billing always anchors to the Studio (ADR-003), regardless of
    ``studio_type`` or the Company's ``billing_mode``.
    """

    studio_id: StudioId
    platform_id: PlatformId
    name: str
    studio_type: StudioType
    status: StudioStatus = StudioStatus.ACTIVE
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # ------------------------------------------------------------------
    # Domain predicates
    # ------------------------------------------------------------------

    @property
    def is_provider(self) -> bool:
        """True when the Studio can manage multiple Companies."""
        return self.studio_type == StudioType.PROVIDER

    @property
    def is_self(self) -> bool:
        """True when the Studio is in 1:1 self-managed mode."""
        return self.studio_type == StudioType.SELF

    @property
    def is_active(self) -> bool:
        return self.status == StudioStatus.ACTIVE

    @property
    def is_archived(self) -> bool:
        """True after delegation to a provider studio (ADR-007)."""
        return self.status == StudioStatus.ARCHIVED
