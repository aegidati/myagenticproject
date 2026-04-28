"""Domain value objects and enums.

All types in this module are pure Python — no framework dependencies.
They establish the vocabulary of the 3-level domain model (ADR-001).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


# ---------------------------------------------------------------------------
# Typed identifiers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PlatformId:
    """Identity of the singleton Platform."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class StudioId:
    """Identity of a Studio (Tenant).

    Aligns with ``studio_id`` in JWT claims and RequestContext.
    """

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class CompanyId:
    """Identity of a Company (Sub-Tenant).

    Aligns with ``current_company_id`` in JWT claims and RequestContext.
    """

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class UserId:
    """Identity of an authenticated user.

    Aligns with ``user_id`` in JWT claims and RequestContext.
    """

    value: str

    def __str__(self) -> str:
        return self.value


# ---------------------------------------------------------------------------
# Studio enums (ADR-002)
# ---------------------------------------------------------------------------


class StudioType(str, Enum):
    """Determines the operating mode of a Studio.

    STUDIO_PROVIDER
        Manages multiple Companies.  No upper bound on Company count.

    STUDIO_SELF
        Represents a self-managed Company.  Has a strict 1:1 constraint
        with its single active Company.  May be archived on delegation
        to a provider studio (ADR-007).
    """

    PROVIDER = "STUDIO_PROVIDER"
    SELF = "STUDIO_SELF"


class StudioStatus(str, Enum):
    """Lifecycle status of a Studio.

    ACTIVE
        Normal operating state.

    ARCHIVED
        Set when a STUDIO_SELF delegates its Company to a provider studio
        (ADR-007).  An archived studio accepts no new operations.
    """

    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


# ---------------------------------------------------------------------------
# Company enums (ADR-004, ADR-006)
# ---------------------------------------------------------------------------


class BillingMode(str, Enum):
    """Who holds the billing responsibility for a Company (ADR-004).

    The Studio always remains the technical and contractual root (ADR-003);
    this enum only controls *who pays*.

    STUDIO_PAYS
        The Studio covers costs on behalf of the Company.
        Typical for reseller / service-provider scenarios.

    COMPANY_PAYS
        The Company is financially autonomous.
    """

    STUDIO_PAYS = "STUDIO_PAYS"
    COMPANY_PAYS = "COMPANY_PAYS"


class CompanyStatus(str, Enum):
    """Lifecycle status of a Company.

    ACTIVE
        Normal operating state.

    PENDING_APPROVAL
        Created via VAT/fiscal-code onboarding; awaits Platform or Studio
        approval (ADR-006).

    INACTIVE
        Temporarily suspended.

    ARCHIVED
        Soft-deleted; no further operations allowed.
    """

    ACTIVE = "ACTIVE"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    INACTIVE = "INACTIVE"
    ARCHIVED = "ARCHIVED"


class OnboardingMode(str, Enum):
    """How a Company joined the platform (ADR-006).

    ACTIVATION_CODE
        Invited via a scoped code issued by Platform or Studio.

    VAT_FISCAL_CODE
        Self-registered using fiscal identification data.
    """

    ACTIVATION_CODE = "ACTIVATION_CODE"
    VAT_FISCAL_CODE = "VAT_FISCAL_CODE"
