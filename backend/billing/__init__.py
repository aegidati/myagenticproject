"""Billing subsystem public API.

This package defines the billing boundary for the SaaS template:
contracts, value objects, and limit models.  No concrete payment or
pricing logic is included — see ``infrastructure/billing/`` for
provider implementations.

Architecture
------------
* Billing is *always* anchored to the Studio (ADR-003).
* Company billing mode (STUDIO_PAYS / COMPANY_PAYS) is surfaced at the
  boundary without leaking into core domain models (ADR-004).
* Trial limits are immutable constants aligned with ADR-005.

Public API
----------
Interfaces (ABCs):
    AbstractSubscriptionService, AbstractPlanProvider,
    AbstractUsageLimitEvaluator, AbstractBillingProvider,
    AbstractTrialEnforcer

Value objects / models:
    SubscriptionId, PlanId, PlanTier, SubscriptionStatus,
    StudioBillingAnchor, StudioBillingContext, CompanyBillingEntry,
    TrialLimits, DEFAULT_TRIAL_LIMITS

Exceptions:
    TrialLimitExceededError
"""

from billing.interfaces import (
    AbstractBillingProvider,
    AbstractPlanProvider,
    AbstractSubscriptionService,
    AbstractUsageLimitEvaluator,
)
from billing.models import (
    PlanId,
    PlanTier,
    StudioBillingAnchor,
    SubscriptionId,
    SubscriptionStatus,
)
from billing.studio_billing import (
    CompanyBillingEntry,
    StudioBillingContext,
)
from billing.trial_enforcement import (
    AbstractTrialEnforcer,
    DEFAULT_TRIAL_LIMITS,
    TrialLimitExceededError,
    TrialLimits,
)

__all__ = [
    # interfaces
    "AbstractSubscriptionService",
    "AbstractPlanProvider",
    "AbstractUsageLimitEvaluator",
    "AbstractBillingProvider",
    "AbstractTrialEnforcer",
    # value objects
    "SubscriptionId",
    "PlanId",
    "PlanTier",
    "SubscriptionStatus",
    "StudioBillingAnchor",
    "StudioBillingContext",
    "CompanyBillingEntry",
    "TrialLimits",
    "DEFAULT_TRIAL_LIMITS",
    # exceptions
    "TrialLimitExceededError",
]
