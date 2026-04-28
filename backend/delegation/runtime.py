"""Runtime wiring for delegation API endpoints.

This module provides two factory functions:

* ``build_default_runtime`` — lightweight in-memory adapters for the
  template / development phase (no real DB required).
* ``build_runtime_from_settings`` — selects concrete adapters based on
  the configured ``database.db_adapter`` value (postgresql, mongodb,
  sqlserver).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Callable

from delegation.transfer import (
    AbstractBillingReevaluationHook,
    AbstractDelegationRequestRepository,
    AbstractTransactionManager,
    AbstractUserRoleMigrationService,
    DelegationRequest,
    DelegationStatus,
    DelegationWorkflowService,
)
from observability import InMemoryAuditPublisher
from repositories.company_repo import AbstractCompanyRepository
from repositories.studio_repo import AbstractStudioRepository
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


class InMemoryCompanyRepository(AbstractCompanyRepository):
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


class InMemoryStudioRepository(AbstractStudioRepository):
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


class InMemoryDelegationRequestRepository(AbstractDelegationRequestRepository):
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


class NoOpRoleMigrationService(AbstractUserRoleMigrationService):
    def remap_self_studio_users_to_company_roles(
        self,
        source_studio_id: StudioId,
        company_id: CompanyId,
        company_roles: tuple,
    ) -> None:
        return None


class NoOpBillingReevaluationHook(AbstractBillingReevaluationHook):
    def request_re_evaluation(
        self,
        studio_id: StudioId,
        company_id: CompanyId,
    ) -> None:
        return None


class UnitOfWorkTransactionManager(AbstractTransactionManager):
    """Simple transaction wrapper for in-memory phase."""

    def run_in_transaction(self, operation: Callable):
        return operation()


@dataclass(frozen=True)
class DelegationRuntime:
    """Container for delegation API dependencies."""

    service: DelegationWorkflowService
    delegation_repo: AbstractDelegationRequestRepository
    studio_repo: AbstractStudioRepository


def build_default_runtime() -> DelegationRuntime:
    """Build a default in-memory runtime with seed entities for API tests."""
    company_id = CompanyId("c-1")
    source_studio_id = StudioId("s-self")
    target_studio_id = StudioId("s-provider")

    companies = {
        company_id: Company(
            company_id=company_id,
            studio_id=source_studio_id,
            name="Beta Corp",
            status=CompanyStatus.ACTIVE,
            billing_mode=BillingMode.STUDIO_PAYS,
            onboarding_mode=OnboardingMode.ACTIVATION_CODE,
            created_at=datetime.now(timezone.utc),
        )
    }

    studios = {
        source_studio_id: Studio(
            studio_id=source_studio_id,
            platform_id=PlatformId("p-1"),
            name="Self Studio",
            studio_type=StudioType.SELF,
            status=StudioStatus.ACTIVE,
            created_at=datetime.now(timezone.utc),
        ),
        target_studio_id: Studio(
            studio_id=target_studio_id,
            platform_id=PlatformId("p-1"),
            name="Provider Studio",
            studio_type=StudioType.PROVIDER,
            status=StudioStatus.ACTIVE,
            created_at=datetime.now(timezone.utc),
        ),
        StudioId("s-other-provider"): Studio(
            studio_id=StudioId("s-other-provider"),
            platform_id=PlatformId("p-1"),
            name="Other Provider",
            studio_type=StudioType.PROVIDER,
            status=StudioStatus.ACTIVE,
            created_at=datetime.now(timezone.utc),
        ),
        StudioId("s-not-provider"): Studio(
            studio_id=StudioId("s-not-provider"),
            platform_id=PlatformId("p-1"),
            name="Non Provider",
            studio_type=StudioType.SELF,
            status=StudioStatus.ACTIVE,
            created_at=datetime.now(timezone.utc),
        ),
    }

    company_repo = InMemoryCompanyRepository(companies)
    studio_repo = InMemoryStudioRepository(studios, companies)
    delegation_repo = InMemoryDelegationRequestRepository()
    audit_publisher = InMemoryAuditPublisher()

    service = DelegationWorkflowService(
        company_repo=company_repo,
        studio_repo=studio_repo,
        delegation_repo=delegation_repo,
        role_migration_service=NoOpRoleMigrationService(),
        billing_hook=NoOpBillingReevaluationHook(),
        transaction_manager=UnitOfWorkTransactionManager(),
        audit_publisher=audit_publisher,
    )

    return DelegationRuntime(
        service=service,
        delegation_repo=delegation_repo,
        studio_repo=studio_repo,
    )


def build_runtime_from_settings() -> DelegationRuntime:
    """Build a runtime wired to concrete DB adapters selected by settings.

    The active adapter is determined by ``settings.database.db_adapter``:

    * ``"postgresql"`` — SQLAlchemy session connected to a PostgreSQL DB.
    * ``"mongodb"``    — pymongo client connected to a MongoDB instance.
    * ``"sqlserver"``  — SQLAlchemy session connected to SQL Server.

    Raises
    ------
    ValueError
        When ``db_adapter`` does not match any known value.
    """
    from settings import settings  # local import to avoid circular deps

    db_adapter = settings.database.db_adapter.lower()
    db_url = settings.database.db_url

    company_repo: AbstractCompanyRepository
    studio_repo: AbstractStudioRepository
    delegation_repo: AbstractDelegationRequestRepository

    if db_adapter == "postgresql":
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        from adapters.postgresql import (
            PostgresCompanyRepository,
            PostgresDelegationRequestRepository,
            PostgresStudioRepository,
        )

        engine = create_engine(db_url)
        Session = sessionmaker(bind=engine)
        session = Session()
        company_repo = PostgresCompanyRepository(session)
        studio_repo = PostgresStudioRepository(session)
        delegation_repo = PostgresDelegationRequestRepository(session)

    elif db_adapter == "mongodb":
        from urllib.parse import urlparse

        from pymongo import MongoClient

        from adapters.mongodb import (
            MongoDelegationRequestRepository,
            MongoCompanyRepository,
            MongoStudioRepository,
        )

        parsed = urlparse(db_url)
        db_name = parsed.path.lstrip("/") or "saas_db"
        client: MongoClient = MongoClient(db_url)
        db = client[db_name]
        company_repo = MongoCompanyRepository(db)
        studio_repo = MongoStudioRepository(db)
        delegation_repo = MongoDelegationRequestRepository(db)

    elif db_adapter == "sqlserver":
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        from adapters.sqlserver import (
            SqlServerCompanyRepository,
            SqlServerDelegationRequestRepository,
            SqlServerStudioRepository,
        )

        engine = create_engine(db_url)
        Session = sessionmaker(bind=engine)
        session = Session()
        company_repo = SqlServerCompanyRepository(session)
        studio_repo = SqlServerStudioRepository(session)
        delegation_repo = SqlServerDelegationRequestRepository(session)

    else:
        raise ValueError(
            f"Unknown database adapter '{db_adapter}'."
            " Supported values: postgresql, mongodb, sqlserver."
        )

    audit_publisher = InMemoryAuditPublisher()

    service = DelegationWorkflowService(
        company_repo=company_repo,
        studio_repo=studio_repo,
        delegation_repo=delegation_repo,
        role_migration_service=NoOpRoleMigrationService(),
        billing_hook=NoOpBillingReevaluationHook(),
        transaction_manager=UnitOfWorkTransactionManager(),
        audit_publisher=audit_publisher,
    )

    return DelegationRuntime(
        service=service,
        delegation_repo=delegation_repo,
        studio_repo=studio_repo,
    )
