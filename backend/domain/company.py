"""Company entity — Sub-Tenant-level domain object.

A Company is the operational business entity of the 3-level model
(ADR-001).  Every Company must belong to a Studio — no orphan companies.

Billing responsibility is expressed via ``billing_mode`` (ADR-004):
the Studio always remains the technical and contractual root (ADR-003),
but a Company may be financially autonomous (COMPANY_PAYS).

Companies may join via invitation (ACTIVATION_CODE) or fiscal
self-registration (VAT_FISCAL_CODE) — see ADR-006.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from domain.value_objects import (
    BillingMode,
    CompanyId,
    CompanyStatus,
    OnboardingMode,
    StudioId,
)


@dataclass(frozen=True)
class Company:
    """Sub-Tenant operational entity; child of a Studio.

    Attributes
    ----------
    company_id:
        Unique identifier of this Company.
    studio_id:
        The Studio (parent Tenant) this Company belongs to.
        Cannot be None — orphan companies are forbidden (ADR-001).
    name:
        Human-readable name of the company / business.
    status:
        Lifecycle status of the Company (ADR-006).
        Starts as PENDING_APPROVAL for VAT/fiscal self-registration.
    billing_mode:
        Who pays for this Company's usage (ADR-004).
    onboarding_mode:
        How this Company joined the platform (ADR-006).
    vat_number:
        VAT identifier; required when ``onboarding_mode`` is
        VAT_FISCAL_CODE.
    fiscal_code:
        Fiscal/tax code; required when ``onboarding_mode`` is
        VAT_FISCAL_CODE.
    created_at:
        UTC timestamp of when the Company record was created.

    Notes
    -----
    The presence/validity of ``vat_number`` and ``fiscal_code`` is
    enforced at the application layer, not here.
    """

    company_id: CompanyId
    studio_id: StudioId
    name: str
    status: CompanyStatus
    billing_mode: BillingMode
    onboarding_mode: OnboardingMode
    vat_number: str | None = None
    fiscal_code: str | None = None
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # ------------------------------------------------------------------
    # Domain predicates
    # ------------------------------------------------------------------

    @property
    def is_active(self) -> bool:
        return self.status == CompanyStatus.ACTIVE

    @property
    def is_pending(self) -> bool:
        """True when awaiting Platform or Studio approval (ADR-006)."""
        return self.status == CompanyStatus.PENDING_APPROVAL

    @property
    def is_archived(self) -> bool:
        return self.status == CompanyStatus.ARCHIVED

    @property
    def studio_pays(self) -> bool:
        """True when the Studio covers costs for this Company (ADR-004)."""
        return self.billing_mode == BillingMode.STUDIO_PAYS

    @property
    def company_pays(self) -> bool:
        """True when the Company is financially autonomous (ADR-004)."""
        return self.billing_mode == BillingMode.COMPANY_PAYS
