"""Unit tests for billing boundaries and contracts (Issue #7).

Tests verify:
- Value object construction and immutability
- Enum values aligned with ADRs
- StudioBillingContext predicates and helpers
- TrialLimits defaults from ADR-005
- TrialLimitExceededError message formatting
- Abstract interfaces can be subclassed (contract satisfaction)
- StudioBillingAnchor construction
"""

import pytest

from billing import (
    AbstractBillingProvider,
    AbstractPlanProvider,
    AbstractSubscriptionService,
    AbstractTrialEnforcer,
    AbstractUsageLimitEvaluator,
    CompanyBillingEntry,
    DEFAULT_TRIAL_LIMITS,
    PlanId,
    PlanTier,
    StudioBillingAnchor,
    StudioBillingContext,
    SubscriptionId,
    SubscriptionStatus,
    TrialLimitExceededError,
    TrialLimits,
)
from domain.value_objects import BillingMode, CompanyId, StudioId


# ---------------------------------------------------------------------------
# Value object tests
# ---------------------------------------------------------------------------


class TestBillingValueObjects:
    def test_subscription_id_immutable(self):
        sid = SubscriptionId("sub-1")
        with pytest.raises(Exception):
            sid.value = "tampered"  # type: ignore[misc]

    def test_subscription_id_str(self):
        assert str(SubscriptionId("sub-42")) == "sub-42"

    def test_plan_id_equality(self):
        assert PlanId("plan-a") == PlanId("plan-a")
        assert PlanId("plan-a") != PlanId("plan-b")

    def test_studio_billing_anchor_construction(self):
        anchor = StudioBillingAnchor(studio_id="s-1", subscription_id=SubscriptionId("sub-1"))
        assert anchor.studio_id == "s-1"
        assert anchor.subscription_id == SubscriptionId("sub-1")

    def test_studio_billing_anchor_no_subscription(self):
        anchor = StudioBillingAnchor(studio_id="s-1")
        assert anchor.subscription_id is None

    def test_studio_billing_anchor_immutable(self):
        anchor = StudioBillingAnchor(studio_id="s-1")
        with pytest.raises(Exception):
            anchor.studio_id = "tampered"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Enum value tests (ADR alignment)
# ---------------------------------------------------------------------------


class TestBillingEnums:
    def test_plan_tier_values(self):
        assert PlanTier.TRIAL.value == "TRIAL"
        assert PlanTier.STARTER.value == "STARTER"
        assert PlanTier.PROFESSIONAL.value == "PROFESSIONAL"
        assert PlanTier.ENTERPRISE.value == "ENTERPRISE"

    def test_subscription_status_values(self):
        assert SubscriptionStatus.ACTIVE.value == "ACTIVE"
        assert SubscriptionStatus.TRIAL.value == "TRIAL"
        assert SubscriptionStatus.PAST_DUE.value == "PAST_DUE"
        assert SubscriptionStatus.CANCELED.value == "CANCELED"
        assert SubscriptionStatus.EXPIRED.value == "EXPIRED"


# ---------------------------------------------------------------------------
# StudioBillingContext
# ---------------------------------------------------------------------------


class TestStudioBillingContext:
    def _make(
        self,
        status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
        tier: PlanTier = PlanTier.STARTER,
        companies: list[CompanyBillingEntry] | None = None,
    ) -> StudioBillingContext:
        return StudioBillingContext(
            studio_id=StudioId("s-1"),
            subscription_id=SubscriptionId("sub-1"),
            subscription_status=status,
            plan_id=PlanId("plan-starter"),
            plan_tier=tier,
            companies=companies or [],
        )

    def test_is_active(self):
        ctx = self._make(status=SubscriptionStatus.ACTIVE)
        assert ctx.is_active is True
        assert ctx.is_trial is False

    def test_is_trial(self):
        ctx = self._make(status=SubscriptionStatus.TRIAL, tier=PlanTier.TRIAL)
        assert ctx.is_trial is True
        assert ctx.is_active is False

    def test_billing_mode_for_known_company(self):
        entries = [
            CompanyBillingEntry(company_id=CompanyId("c-1"), billing_mode=BillingMode.STUDIO_PAYS),
            CompanyBillingEntry(company_id=CompanyId("c-2"), billing_mode=BillingMode.COMPANY_PAYS),
        ]
        ctx = self._make(companies=entries)
        assert ctx.billing_mode_for(CompanyId("c-1")) == BillingMode.STUDIO_PAYS
        assert ctx.billing_mode_for(CompanyId("c-2")) == BillingMode.COMPANY_PAYS

    def test_billing_mode_for_unknown_company_returns_none(self):
        ctx = self._make()
        assert ctx.billing_mode_for(CompanyId("unknown")) is None

    def test_immutability(self):
        ctx = self._make()
        with pytest.raises(Exception):
            ctx.studio_id = StudioId("tampered")  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TrialLimits (ADR-005)
# ---------------------------------------------------------------------------


class TestTrialLimits:
    def test_default_limits(self):
        assert DEFAULT_TRIAL_LIMITS.max_companies == 3
        assert DEFAULT_TRIAL_LIMITS.max_studio_users == 2
        assert DEFAULT_TRIAL_LIMITS.max_company_users == 2

    def test_custom_limits(self):
        limits = TrialLimits(max_companies=5, max_studio_users=10, max_company_users=10)
        assert limits.max_companies == 5

    def test_trial_limits_immutable(self):
        with pytest.raises(Exception):
            DEFAULT_TRIAL_LIMITS.max_companies = 99  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TrialLimitExceededError
# ---------------------------------------------------------------------------


class TestTrialLimitExceededError:
    def test_message_contains_context(self):
        exc = TrialLimitExceededError("max_companies", current=3, maximum=3)
        assert "max_companies" in str(exc)
        assert "3/3" in str(exc)

    def test_attributes(self):
        exc = TrialLimitExceededError("max_studio_users", current=2, maximum=2)
        assert exc.limit_type == "max_studio_users"
        assert exc.current == 2
        assert exc.maximum == 2

    def test_is_exception(self):
        exc = TrialLimitExceededError("max_company_users", current=2, maximum=2)
        assert isinstance(exc, Exception)


# ---------------------------------------------------------------------------
# Interface contract tests — verify ABCs are correctly structured
# ---------------------------------------------------------------------------


class TestAbstractInterfaces:
    """Verify that concrete subclasses must implement all abstract methods."""

    def test_plan_provider_requires_implementation(self):
        with pytest.raises(TypeError):
            AbstractPlanProvider()  # type: ignore[abstract]

    def test_subscription_service_requires_implementation(self):
        with pytest.raises(TypeError):
            AbstractSubscriptionService()  # type: ignore[abstract]

    def test_usage_limit_evaluator_requires_implementation(self):
        with pytest.raises(TypeError):
            AbstractUsageLimitEvaluator()  # type: ignore[abstract]

    def test_billing_provider_requires_implementation(self):
        with pytest.raises(TypeError):
            AbstractBillingProvider()  # type: ignore[abstract]

    def test_trial_enforcer_requires_implementation(self):
        with pytest.raises(TypeError):
            AbstractTrialEnforcer()  # type: ignore[abstract]

    def test_concrete_subscription_service_satisfies_contract(self):
        """A fully implemented subclass must be instantiable."""

        class StubSubscriptionService(AbstractSubscriptionService):
            def get_anchor(self, studio_id):
                return StudioBillingAnchor(studio_id=str(studio_id))

            def get_status(self, subscription_id):
                return SubscriptionStatus.ACTIVE

            def get_effective_payer(self, studio_id, company_id):
                return BillingMode.STUDIO_PAYS

        svc = StubSubscriptionService()
        assert svc.get_effective_payer(StudioId("s-1"), CompanyId("c-1")) == BillingMode.STUDIO_PAYS

    def test_concrete_plan_provider_satisfies_contract(self):
        class StubPlanProvider(AbstractPlanProvider):
            def get_plan_tier(self, plan_id):
                return PlanTier.TRIAL

            def is_trial_plan(self, plan_id):
                return True

        provider = StubPlanProvider()
        assert provider.is_trial_plan(PlanId("any")) is True
