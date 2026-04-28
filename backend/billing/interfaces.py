"""Billing boundary contracts — abstract interfaces only.

This module defines *what* the billing subsystem must provide, without
prescribing *how* it is implemented.  Concrete implementations (e.g.
Stripe, Paddle, or a stub) will live in ``infrastructure/billing/`` and
must satisfy these interfaces.

Architecture notes
------------------
* All interfaces are pure ABCs — no framework, no I/O.
* The billing anchor is always the Studio (ADR-003).  No interface
  accepts a ``company_id`` as the primary billing subject.
* ``BillingMode`` (STUDIO_PAYS / COMPANY_PAYS) is reflected at the
  boundary via ``AbstractSubscriptionService.get_effective_payer``.
* Trial limits (ADR-005) are enforced via ``AbstractTrialEnforcer``,
  kept separate from ``AbstractUsageLimitEvaluator`` to allow
  independent evolution.
* ``AbstractBillingProvider`` is the anti-corruption layer for external
  payment systems.  It must never expose provider-specific types to the
  rest of the domain.

Extension points
----------------
To add a new billing provider:
1. Implement ``AbstractBillingProvider`` in ``infrastructure/billing/``.
2. Wire it into the dependency injection container.
3. No domain or application code should change.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from billing.models import PlanId, PlanTier, StudioBillingAnchor, SubscriptionId, SubscriptionStatus
from domain.value_objects import BillingMode, CompanyId, StudioId


# ---------------------------------------------------------------------------
# Plan provider
# ---------------------------------------------------------------------------


class AbstractPlanProvider(ABC):
    """Contract for retrieving available billing plans.

    Implementations may source plans from configuration, a database, or
    a remote billing provider.  No pricing logic belongs here.
    """

    @abstractmethod
    def get_plan_tier(self, plan_id: PlanId) -> PlanTier:
        """Return the tier of the given plan.

        Raises
        ------
        KeyError
            If the plan_id is not recognised.
        """

    @abstractmethod
    def is_trial_plan(self, plan_id: PlanId) -> bool:
        """Return True if the plan is a trial plan (ADR-005)."""


# ---------------------------------------------------------------------------
# Subscription service
# ---------------------------------------------------------------------------


class AbstractSubscriptionService(ABC):
    """Contract for querying and managing Studio subscriptions.

    Billing is always anchored to the Studio (ADR-003).  Company-level
    billing mode (ADR-004) is surfaced via ``get_effective_payer`` to
    allow the application layer to route payment responsibility without
    leaking billing logic into domain models.
    """

    @abstractmethod
    def get_anchor(self, studio_id: StudioId) -> StudioBillingAnchor:
        """Return the billing anchor for the given Studio.

        The anchor links the Studio to its current subscription, if any.
        """

    @abstractmethod
    def get_status(self, subscription_id: SubscriptionId) -> SubscriptionStatus:
        """Return the current lifecycle status of a subscription."""

    @abstractmethod
    def get_effective_payer(
        self,
        studio_id: StudioId,
        company_id: CompanyId,
    ) -> BillingMode:
        """Return who pays for the given Company within a Studio (ADR-004).

        Returns
        -------
        BillingMode.STUDIO_PAYS
            The Studio covers costs for this Company.
        BillingMode.COMPANY_PAYS
            The Company is financially autonomous.
        """


# ---------------------------------------------------------------------------
# Usage / limit evaluator
# ---------------------------------------------------------------------------


class AbstractUsageLimitEvaluator(ABC):
    """Contract for evaluating whether a Studio is within its plan limits.

    Implementations inspect the current usage counts against the limits
    associated with the Studio's active plan.  No pricing or billing
    provider interaction is required.
    """

    @abstractmethod
    def can_add_company(self, studio_id: StudioId) -> bool:
        """Return True if the Studio may create or activate another Company."""

    @abstractmethod
    def can_add_studio_user(self, studio_id: StudioId) -> bool:
        """Return True if the Studio may invite another Studio-level user."""

    @abstractmethod
    def can_add_company_user(self, studio_id: StudioId, company_id: CompanyId) -> bool:
        """Return True if the Company may have another user added."""


# ---------------------------------------------------------------------------
# External billing provider (anti-corruption layer)
# ---------------------------------------------------------------------------


class AbstractBillingProvider(ABC):
    """Anti-corruption layer for external payment/subscription platforms.

    This interface isolates the rest of the codebase from provider-specific
    concepts (Stripe Customer, Paddle Subscription, etc.).  All methods
    use domain types only — no provider SDK types may appear in signatures.

    Implementations live in ``infrastructure/billing/`` and are injected
    at the application boundary.

    Notes
    -----
    Methods are intentionally minimal stubs.  They will be expanded in a
    dedicated infrastructure issue when a concrete provider is chosen.
    """

    @abstractmethod
    def create_subscription(
        self,
        studio_id: StudioId,
        plan_id: PlanId,
    ) -> SubscriptionId:
        """Create a new subscription for a Studio and return its ID."""

    @abstractmethod
    def cancel_subscription(self, subscription_id: SubscriptionId) -> None:
        """Cancel an active subscription immediately or at period end."""

    @abstractmethod
    def get_subscription_status(
        self, subscription_id: SubscriptionId
    ) -> SubscriptionStatus:
        """Retrieve the current status from the external provider."""
