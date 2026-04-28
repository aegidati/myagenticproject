"""Studio billing context helpers.

This module provides the read-side representation of a Studio's billing
state: what subscription it holds, what plan tier it is on, and the
billing mode for each of its Companies.

None of the types here contain business rules or pricing logic.  They
are plain data containers that the application layer assembles from the
billing service contracts defined in ``billing.interfaces``.

Reference: ADR-003 (billing anchor at Studio), ADR-004 (company billing
mode).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from billing.models import PlanId, PlanTier, SubscriptionId, SubscriptionStatus
from domain.value_objects import BillingMode, CompanyId, StudioId


@dataclass(frozen=True)
class CompanyBillingEntry:
    """Billing-mode record for a single Company within a Studio.

    Attributes
    ----------
    company_id:
        The Company this entry refers to.
    billing_mode:
        Who pays for this Company (ADR-004).
    """

    company_id: CompanyId
    billing_mode: BillingMode


@dataclass(frozen=True)
class StudioBillingContext:
    """Read-side snapshot of a Studio's billing state.

    This value object is assembled by the application layer on demand
    (e.g. to render billing dashboards or to gate feature access).  It
    is never persisted as-is.

    Attributes
    ----------
    studio_id:
        The Studio that is the billing root (ADR-003).
    subscription_id:
        The current subscription, if one exists.
    subscription_status:
        Current lifecycle status of the subscription.
    plan_id:
        The active plan.  May be None before first subscription.
    plan_tier:
        Resolved tier of the active plan.
    companies:
        Per-Company billing mode entries for all Companies belonging
        to this Studio.
    """

    studio_id: StudioId
    subscription_id: SubscriptionId | None
    subscription_status: SubscriptionStatus
    plan_id: PlanId | None
    plan_tier: PlanTier
    companies: list[CompanyBillingEntry] = field(default_factory=list)

    @property
    def is_trial(self) -> bool:
        """True when the Studio is on a trial plan."""
        return self.plan_tier == PlanTier.TRIAL

    @property
    def is_active(self) -> bool:
        """True when the subscription is in a paying, active state."""
        return self.subscription_status == SubscriptionStatus.ACTIVE

    def billing_mode_for(self, company_id: CompanyId) -> BillingMode | None:
        """Return the billing mode for a specific Company, or None if not found."""
        for entry in self.companies:
            if entry.company_id == company_id:
                return entry.billing_mode
        return None
