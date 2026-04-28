"""Billing value objects and enums.

All types are pure Python — no framework or persistence dependencies.

These types establish the vocabulary of the billing boundary and are
shared by all billing interfaces and the application layer.  They
deliberately contain no business logic or pricing assumptions.

References: ADR-003 (billing anchor at Studio), ADR-004 (company billing
mode), ADR-005 (trial limits).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


# ---------------------------------------------------------------------------
# Typed identifiers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SubscriptionId:
    """Opaque identifier for a Studio subscription record."""

    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class PlanId:
    """Opaque identifier for a billing plan."""

    value: str

    def __str__(self) -> str:
        return self.value


# ---------------------------------------------------------------------------
# Plan and subscription enums
# ---------------------------------------------------------------------------


class PlanTier(str, Enum):
    """Tier classification of a billing plan.

    TRIAL
        Time-limited free tier.  Subject to hard limits defined in
        ``TrialLimits`` (ADR-005).  No payment required.

    STARTER
        Entry-level paid tier.  Specific limits are defined outside the
        domain.

    PROFESSIONAL
        Mid-level paid tier.

    ENTERPRISE
        Top-level tier; typically negotiated per Studio.
    """

    TRIAL = "TRIAL"
    STARTER = "STARTER"
    PROFESSIONAL = "PROFESSIONAL"
    ENTERPRISE = "ENTERPRISE"


class SubscriptionStatus(str, Enum):
    """Lifecycle status of a Studio subscription.

    ACTIVE
        The Studio has a current, valid subscription.

    TRIAL
        The Studio is within the trial period.

    PAST_DUE
        Payment failed; grace period may apply.

    CANCELED
        Subscription explicitly canceled; no further renewals.

    EXPIRED
        Trial or subscription period ended without renewal.
    """

    ACTIVE = "ACTIVE"
    TRIAL = "TRIAL"
    PAST_DUE = "PAST_DUE"
    CANCELED = "CANCELED"
    EXPIRED = "EXPIRED"


# ---------------------------------------------------------------------------
# Billing context value object (anchor)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StudioBillingAnchor:
    """Identifies the billing anchor for a given context.

    Per ADR-003, billing is *always* anchored to the Studio.  This value
    object makes that relationship explicit at the boundary between the
    billing subsystem and the rest of the domain.

    Attributes
    ----------
    studio_id:
        The Studio that is the contractual billing root.
    subscription_id:
        The current active subscription for that Studio.  May be None
        when the subscription has not yet been created (e.g. during
        onboarding).
    """

    studio_id: str
    subscription_id: SubscriptionId | None = None
