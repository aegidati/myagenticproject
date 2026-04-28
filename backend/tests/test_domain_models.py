"""Unit tests for core domain models (Issue #6).

Tests verify:
- Entity construction and attribute propagation
- Domain predicates for all entities
- Enum values aligned with ADRs
- Frozen (immutability) enforcement
- Value object identity and equality
"""

import pytest
from datetime import datetime, timezone

from domain import (
    BillingMode,
    Company,
    CompanyId,
    CompanyStatus,
    OnboardingMode,
    Platform,
    PlatformId,
    Studio,
    StudioId,
    StudioStatus,
    StudioType,
    UserId,
)


# ---------------------------------------------------------------------------
# Value object tests
# ---------------------------------------------------------------------------


class TestValueObjects:
    def test_platform_id_equality(self):
        assert PlatformId("p-1") == PlatformId("p-1")

    def test_studio_id_str(self):
        assert str(StudioId("s-42")) == "s-42"

    def test_company_id_immutable(self):
        cid = CompanyId("c-1")
        with pytest.raises(Exception):
            cid.value = "tampered"  # type: ignore[misc]

    def test_user_id_equality(self):
        assert UserId("u-1") == UserId("u-1")
        assert UserId("u-1") != UserId("u-2")


# ---------------------------------------------------------------------------
# Enum values (aligned with ADRs)
# ---------------------------------------------------------------------------


class TestEnumValues:
    def test_studio_type_values(self):
        assert StudioType.PROVIDER.value == "STUDIO_PROVIDER"
        assert StudioType.SELF.value == "STUDIO_SELF"

    def test_billing_mode_values(self):
        assert BillingMode.STUDIO_PAYS.value == "STUDIO_PAYS"
        assert BillingMode.COMPANY_PAYS.value == "COMPANY_PAYS"

    def test_company_status_values(self):
        assert CompanyStatus.ACTIVE.value == "ACTIVE"
        assert CompanyStatus.PENDING_APPROVAL.value == "PENDING_APPROVAL"
        assert CompanyStatus.INACTIVE.value == "INACTIVE"
        assert CompanyStatus.ARCHIVED.value == "ARCHIVED"

    def test_onboarding_mode_values(self):
        assert OnboardingMode.ACTIVATION_CODE.value == "ACTIVATION_CODE"
        assert OnboardingMode.VAT_FISCAL_CODE.value == "VAT_FISCAL_CODE"

    def test_studio_status_values(self):
        assert StudioStatus.ACTIVE.value == "ACTIVE"
        assert StudioStatus.ARCHIVED.value == "ARCHIVED"


# ---------------------------------------------------------------------------
# Platform entity
# ---------------------------------------------------------------------------


class TestPlatform:
    def _make(self) -> Platform:
        return Platform(platform_id=PlatformId("plat-1"), name="MyPlatform")

    def test_construction(self):
        p = self._make()
        assert p.platform_id == PlatformId("plat-1")
        assert p.name == "MyPlatform"

    def test_created_at_defaults_to_utc(self):
        p = self._make()
        assert p.created_at.tzinfo is not None

    def test_explicit_created_at(self):
        ts = datetime(2026, 1, 1, tzinfo=timezone.utc)
        p = Platform(platform_id=PlatformId("p-1"), name="X", created_at=ts)
        assert p.created_at == ts

    def test_immutability(self):
        p = self._make()
        with pytest.raises(Exception):
            p.name = "hacked"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Studio entity
# ---------------------------------------------------------------------------


class TestStudio:
    def _make(self, studio_type: StudioType = StudioType.PROVIDER) -> Studio:
        return Studio(
            studio_id=StudioId("s-1"),
            platform_id=PlatformId("plat-1"),
            name="Acme Studio",
            studio_type=studio_type,
        )

    def test_provider_predicates(self):
        s = self._make(StudioType.PROVIDER)
        assert s.is_provider is True
        assert s.is_self is False
        assert s.is_active is True
        assert s.is_archived is False

    def test_self_predicates(self):
        s = self._make(StudioType.SELF)
        assert s.is_self is True
        assert s.is_provider is False

    def test_archived_status(self):
        s = Studio(
            studio_id=StudioId("s-2"),
            platform_id=PlatformId("plat-1"),
            name="Old Studio",
            studio_type=StudioType.SELF,
            status=StudioStatus.ARCHIVED,
        )
        assert s.is_archived is True
        assert s.is_active is False

    def test_default_status_is_active(self):
        s = self._make()
        assert s.status == StudioStatus.ACTIVE

    def test_immutability(self):
        s = self._make()
        with pytest.raises(Exception):
            s.name = "tampered"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Company entity
# ---------------------------------------------------------------------------


class TestCompany:
    def _make(
        self,
        status: CompanyStatus = CompanyStatus.ACTIVE,
        billing_mode: BillingMode = BillingMode.STUDIO_PAYS,
        onboarding_mode: OnboardingMode = OnboardingMode.ACTIVATION_CODE,
    ) -> Company:
        return Company(
            company_id=CompanyId("c-1"),
            studio_id=StudioId("s-1"),
            name="Beta Corp",
            status=status,
            billing_mode=billing_mode,
            onboarding_mode=onboarding_mode,
        )

    def test_construction(self):
        c = self._make()
        assert c.company_id == CompanyId("c-1")
        assert c.studio_id == StudioId("s-1")
        assert c.name == "Beta Corp"

    def test_active_predicates(self):
        c = self._make(status=CompanyStatus.ACTIVE)
        assert c.is_active is True
        assert c.is_pending is False
        assert c.is_archived is False

    def test_pending_predicate(self):
        c = self._make(status=CompanyStatus.PENDING_APPROVAL)
        assert c.is_pending is True
        assert c.is_active is False

    def test_archived_predicate(self):
        c = self._make(status=CompanyStatus.ARCHIVED)
        assert c.is_archived is True

    def test_billing_studio_pays(self):
        c = self._make(billing_mode=BillingMode.STUDIO_PAYS)
        assert c.studio_pays is True
        assert c.company_pays is False

    def test_billing_company_pays(self):
        c = self._make(billing_mode=BillingMode.COMPANY_PAYS)
        assert c.company_pays is True
        assert c.studio_pays is False

    def test_vat_and_fiscal_code_optional(self):
        c = Company(
            company_id=CompanyId("c-2"),
            studio_id=StudioId("s-1"),
            name="Self Reg Corp",
            status=CompanyStatus.PENDING_APPROVAL,
            billing_mode=BillingMode.COMPANY_PAYS,
            onboarding_mode=OnboardingMode.VAT_FISCAL_CODE,
            vat_number="IT12345678901",
            fiscal_code="RSSMRA85M01H501Z",
        )
        assert c.vat_number == "IT12345678901"
        assert c.fiscal_code == "RSSMRA85M01H501Z"

    def test_created_at_defaults_to_utc(self):
        c = self._make()
        assert c.created_at.tzinfo is not None

    def test_immutability(self):
        c = self._make()
        with pytest.raises(Exception):
            c.name = "tampered"  # type: ignore[misc]

    def test_no_orphan_company_requires_studio_id(self):
        """studio_id is a required field — orphan companies cannot exist."""
        with pytest.raises(TypeError):
            Company(  # type: ignore[call-arg]
                company_id=CompanyId("c-3"),
                name="Orphan",
                status=CompanyStatus.ACTIVE,
                billing_mode=BillingMode.STUDIO_PAYS,
                onboarding_mode=OnboardingMode.ACTIVATION_CODE,
            )
