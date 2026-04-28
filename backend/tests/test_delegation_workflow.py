"""Unit tests for Company delegation workflow (Issue #10).

Covers ADR-007 requirements:
- explicit request and explicit acceptance
- transfer to active provider Studio only
- remap STUDIO_SELF users to company roles only
- archive old STUDIO_SELF when empty
- no partial states on mid-flow failures
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import copy

import pytest

from auth.jwt_handler import Role
from delegation.transfer import (
    AbstractBillingReevaluationHook,
    AbstractDelegationRequestRepository,
    AbstractTransactionManager,
    AbstractUserRoleMigrationService,
    CompanyArchivedError,
    CompanyNotFoundError,
    DelegationAlreadyProcessedError,
    DelegationRequest,
    DelegationRequestNotFoundError,
    DelegationStatus,
    DelegationWorkflowService,
    InvalidTargetStudioError,
)
from domain import (
    BillingMode,
    Company,
    CompanyId,
    CompanyStatus,
    OnboardingMode,
    PlatformId,
    Studio,
    StudioId,
    StudioStatus,
    StudioType,
)
from repositories.company_repo import AbstractCompanyRepository
from repositories.studio_repo import AbstractStudioRepository


class InMemoryCompanyRepo(AbstractCompanyRepository):
    def __init__(self, companies: dict[CompanyId, Company]) -> None:
        self._companies = companies

    def get_by_id(self, company_id: CompanyId) -> Company | None:
        return self._companies.get(company_id)

    def reassign_to_studio(
        self,
        company_id: CompanyId,
        studio_id: StudioId,
    ) -> None:
        current = self._companies[company_id]
        self._companies[company_id] = replace(current, studio_id=studio_id)


class InMemoryStudioRepo(AbstractStudioRepository):
    def __init__(
        self,
        studios: dict[StudioId, Studio],
        companies: dict[CompanyId, Company],
    ) -> None:
        self._studios = studios
        self._companies = companies

    def list_all(self) -> list[Studio]:
        return list(self._studios.values())

    def get_by_id(self, studio_id: StudioId) -> Studio | None:
        return self._studios.get(studio_id)

    def count_active_companies(self, studio_id: StudioId) -> int:
        return sum(
            1
            for company in self._companies.values()
            if company.studio_id == studio_id and not company.is_archived
        )

    def archive(self, studio_id: StudioId) -> None:
        current = self._studios[studio_id]
        self._studios[studio_id] = replace(
            current,
            status=StudioStatus.ARCHIVED,
        )


class InMemoryDelegationRequestRepo(AbstractDelegationRequestRepository):
    def __init__(self) -> None:
        self._requests: dict[str, DelegationRequest] = {}

    def create(self, request: DelegationRequest) -> DelegationRequest:
        self._requests[request.request_id] = request
        return request

    def get_by_id(self, request_id: str) -> DelegationRequest | None:
        return self._requests.get(request_id)

    def update_status(
        self,
        request_id: str,
        status: DelegationStatus,
        decided_by: str,
        rejection_reason: str | None = None,
    ) -> DelegationRequest:
        current = self._requests[request_id]
        updated = replace(
            current,
            status=status,
            decided_by=decided_by,
            rejection_reason=rejection_reason,
        )
        self._requests[request_id] = updated
        return updated


class RoleMigrationSpy(AbstractUserRoleMigrationService):
    def __init__(self, fail: bool = False) -> None:
        self.calls: list[tuple[StudioId, CompanyId, tuple[Role, Role]]] = []
        self._fail = fail

    def remap_self_studio_users_to_company_roles(
        self,
        source_studio_id: StudioId,
        company_id: CompanyId,
        company_roles: tuple[Role, Role],
    ) -> None:
        self.calls.append((source_studio_id, company_id, company_roles))
        if self._fail:
            raise RuntimeError("forced migration failure")


class BillingHookSpy(AbstractBillingReevaluationHook):
    def __init__(self) -> None:
        self.calls: list[tuple[StudioId, CompanyId]] = []

    def request_re_evaluation(
        self,
        studio_id: StudioId,
        company_id: CompanyId,
    ) -> None:
        self.calls.append((studio_id, company_id))


class SnapshotTransactionManager(AbstractTransactionManager):
    """Rollback-capable transaction manager for in-memory test doubles."""

    def __init__(self, objects: list[object]) -> None:
        self._objects = objects

    def run_in_transaction(self, operation):
        snapshots = [copy.deepcopy(obj.__dict__) for obj in self._objects]
        try:
            return operation()
        except Exception:
            for obj, state in zip(self._objects, snapshots):
                for key, old_value in state.items():
                    current_value = obj.__dict__.get(key)
                    if (
                        isinstance(current_value, dict)
                        and isinstance(old_value, dict)
                    ):
                        current_value.clear()
                        current_value.update(old_value)
                        continue
                    if (
                        isinstance(current_value, list)
                        and isinstance(old_value, list)
                    ):
                        current_value.clear()
                        current_value.extend(old_value)
                        continue
                    obj.__dict__[key] = old_value
            raise


@pytest.fixture()
def ids() -> dict[str, object]:
    return {
        "company": CompanyId("c-1"),
        "source": StudioId("s-self"),
        "target": StudioId("s-provider"),
    }


@pytest.fixture()
def stores(ids):
    company = Company(
        company_id=ids["company"],
        studio_id=ids["source"],
        name="Beta Corp",
        status=CompanyStatus.ACTIVE,
        billing_mode=BillingMode.STUDIO_PAYS,
        onboarding_mode=OnboardingMode.ACTIVATION_CODE,
        created_at=datetime.now(timezone.utc),
    )
    source = Studio(
        studio_id=ids["source"],
        platform_id=PlatformId("p-1"),
        name="Self Studio",
        studio_type=StudioType.SELF,
        status=StudioStatus.ACTIVE,
        created_at=datetime.now(timezone.utc),
    )
    target = Studio(
        studio_id=ids["target"],
        platform_id=PlatformId("p-1"),
        name="Provider Studio",
        studio_type=StudioType.PROVIDER,
        status=StudioStatus.ACTIVE,
        created_at=datetime.now(timezone.utc),
    )
    companies = {ids["company"]: company}
    studios = {ids["source"]: source, ids["target"]: target}
    return companies, studios


def _service(companies, studios, fail_migration: bool = False):
    company_repo = InMemoryCompanyRepo(companies)
    studio_repo = InMemoryStudioRepo(studios, companies)
    delegation_repo = InMemoryDelegationRequestRepo()
    role_service = RoleMigrationSpy(fail=fail_migration)
    billing_hook = BillingHookSpy()
    tx = SnapshotTransactionManager(
        [
            company_repo,
            studio_repo,
            delegation_repo,
            role_service,
            billing_hook,
        ]
    )
    service = DelegationWorkflowService(
        company_repo=company_repo,
        studio_repo=studio_repo,
        delegation_repo=delegation_repo,
        role_migration_service=role_service,
        billing_hook=billing_hook,
        transaction_manager=tx,
    )
    return service, delegation_repo, role_service, billing_hook


def test_request_delegation_creates_pending_request(ids, stores):
    companies, studios = stores
    service, _, _, _ = _service(companies, studios)

    req = service.request_delegation(
        request_id="req-1",
        company_id=ids["company"],
        source_studio_id=ids["source"],
        target_studio_id=ids["target"],
        requested_by="user-1",
    )

    assert req.request_id == "req-1"
    assert req.status == DelegationStatus.PENDING


def test_accept_delegation_transfers_company_and_archives_old_self(
    ids,
    stores,
):
    companies, studios = stores
    service, _, role_service, billing_hook = _service(companies, studios)

    service.request_delegation(
        request_id="req-1",
        company_id=ids["company"],
        source_studio_id=ids["source"],
        target_studio_id=ids["target"],
        requested_by="user-1",
    )

    accepted = service.accept_delegation(
        request_id="req-1",
        accepted_by="owner-provider",
    )

    assert accepted.status == DelegationStatus.ACCEPTED
    assert companies[ids["company"]].studio_id == ids["target"]
    assert studios[ids["source"]].status == StudioStatus.ARCHIVED
    assert role_service.calls == [
        (
            ids["source"],
            ids["company"],
            (Role.SUBTENANT_ADMIN, Role.SUBTENANT_MEMBER),
        )
    ]
    assert billing_hook.calls == [(ids["target"], ids["company"])]


def test_reject_delegation_marks_request_rejected(ids, stores):
    companies, studios = stores
    service, _, _, _ = _service(companies, studios)

    service.request_delegation(
        request_id="req-1",
        company_id=ids["company"],
        source_studio_id=ids["source"],
        target_studio_id=ids["target"],
        requested_by="user-1",
    )

    rejected = service.reject_delegation(
        "req-1",
        rejected_by="owner-provider",
        reason="not now",
    )

    assert rejected.status == DelegationStatus.REJECTED
    assert rejected.rejection_reason == "not now"


def test_target_studio_must_be_provider(ids, stores):
    companies, studios = stores
    studios[ids["target"]] = replace(
        studios[ids["target"]],
        studio_type=StudioType.SELF,
    )
    service, _, _, _ = _service(companies, studios)

    with pytest.raises(InvalidTargetStudioError):
        service.request_delegation(
            request_id="req-1",
            company_id=ids["company"],
            source_studio_id=ids["source"],
            target_studio_id=ids["target"],
            requested_by="user-1",
        )


def test_company_not_found_raises_error(ids, stores):
    companies, studios = stores
    service, _, _, _ = _service(companies, studios)

    with pytest.raises(CompanyNotFoundError):
        service.request_delegation(
            request_id="req-1",
            company_id=CompanyId("missing"),
            source_studio_id=ids["source"],
            target_studio_id=ids["target"],
            requested_by="user-1",
        )


def test_company_archived_raises_error(ids, stores):
    companies, studios = stores
    companies[ids["company"]] = replace(
        companies[ids["company"]],
        status=CompanyStatus.ARCHIVED,
    )
    service, _, _, _ = _service(companies, studios)

    with pytest.raises(CompanyArchivedError):
        service.request_delegation(
            request_id="req-1",
            company_id=ids["company"],
            source_studio_id=ids["source"],
            target_studio_id=ids["target"],
            requested_by="user-1",
        )


def test_already_processed_request_is_guarded(ids, stores):
    companies, studios = stores
    service, _, _, _ = _service(companies, studios)

    service.request_delegation(
        request_id="req-1",
        company_id=ids["company"],
        source_studio_id=ids["source"],
        target_studio_id=ids["target"],
        requested_by="user-1",
    )
    service.reject_delegation("req-1", rejected_by="owner-provider")

    with pytest.raises(DelegationAlreadyProcessedError):
        service.accept_delegation("req-1", accepted_by="owner-provider")


def test_missing_request_raises_error(ids, stores):
    companies, studios = stores
    service, _, _, _ = _service(companies, studios)

    with pytest.raises(DelegationRequestNotFoundError):
        service.accept_delegation("missing", accepted_by="owner-provider")


def test_no_partial_state_on_mid_flow_failure(ids, stores):
    companies, studios = stores
    service, delegation_repo, role_service, billing_hook = _service(
        companies,
        studios,
        fail_migration=True,
    )

    service.request_delegation(
        request_id="req-1",
        company_id=ids["company"],
        source_studio_id=ids["source"],
        target_studio_id=ids["target"],
        requested_by="user-1",
    )

    with pytest.raises(RuntimeError, match="forced migration failure"):
        service.accept_delegation("req-1", accepted_by="owner-provider")

    assert companies[ids["company"]].studio_id == ids["source"]
    assert studios[ids["source"]].status == StudioStatus.ACTIVE
    request = delegation_repo.get_by_id("req-1")
    assert request is not None
    assert request.status == DelegationStatus.PENDING
    assert role_service.calls == []
    assert billing_hook.calls == []
