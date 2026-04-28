"""PostgreSQL adapter implementations using SQLAlchemy."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session

from delegation.transfer import (
    AbstractDelegationRequestRepository,
    DelegationRequest,
    DelegationStatus,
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


class PostgresCompanyRepository(AbstractCompanyRepository):
    """Company repository backed by a PostgreSQL database via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, company_id: CompanyId) -> Company | None:
        row = self._session.execute(
            text(
                "SELECT company_id, studio_id, name, status, billing_mode,"
                " onboarding_mode, vat_number, fiscal_code, created_at"
                " FROM companies WHERE company_id = :id"
            ),
            {"id": str(company_id)},
        ).mappings().first()
        if row is None:
            return None
        return Company(
            company_id=CompanyId(row["company_id"]),
            studio_id=StudioId(row["studio_id"]),
            name=row["name"],
            status=CompanyStatus(row["status"]),
            billing_mode=BillingMode(row["billing_mode"]),
            onboarding_mode=OnboardingMode(row["onboarding_mode"]),
            vat_number=row["vat_number"],
            fiscal_code=row["fiscal_code"],
            created_at=row["created_at"],
        )

    def reassign_to_studio(
        self,
        company_id: CompanyId,
        studio_id: StudioId,
    ) -> None:
        self._session.execute(
            text(
                "UPDATE companies SET studio_id = :studio_id"
                " WHERE company_id = :company_id"
            ),
            {"studio_id": str(studio_id), "company_id": str(company_id)},
        )
        self._session.flush()


class PostgresStudioRepository(AbstractStudioRepository):
    """Studio repository backed by a PostgreSQL database via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[Studio]:
        rows = self._session.execute(
            text(
                "SELECT studio_id, platform_id, name, studio_type,"
                " status, created_at"
                " FROM studios"
            )
        ).mappings().all()
        return [
            Studio(
                studio_id=StudioId(row["studio_id"]),
                platform_id=PlatformId(row["platform_id"]),
                name=row["name"],
                studio_type=StudioType(row["studio_type"]),
                status=StudioStatus(row["status"]),
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def get_by_id(self, studio_id: StudioId) -> Studio | None:
        row = self._session.execute(
            text(
                "SELECT studio_id, platform_id, name, studio_type,"
                " status, created_at"
                " FROM studios WHERE studio_id = :id"
            ),
            {"id": str(studio_id)},
        ).mappings().first()
        if row is None:
            return None
        return Studio(
            studio_id=StudioId(row["studio_id"]),
            platform_id=PlatformId(row["platform_id"]),
            name=row["name"],
            studio_type=StudioType(row["studio_type"]),
            status=StudioStatus(row["status"]),
            created_at=row["created_at"],
        )

    def count_active_companies(self, studio_id: StudioId) -> int:
        row = self._session.execute(
            text(
                "SELECT COUNT(*) AS cnt FROM companies"
                " WHERE studio_id = :id AND status != 'ARCHIVED'"
            ),
            {"id": str(studio_id)},
        ).mappings().first()
        return int(row["cnt"]) if row else 0

    def archive(self, studio_id: StudioId) -> None:
        self._session.execute(
            text(
                "UPDATE studios SET status = 'ARCHIVED' WHERE studio_id = :id"
            ),
            {"id": str(studio_id)},
        )
        self._session.flush()


class PostgresDelegationRequestRepository(AbstractDelegationRequestRepository):
    """Delegation request repository backed by PostgreSQL via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, request: DelegationRequest) -> DelegationRequest:
        self._session.execute(
            text(
                "INSERT INTO delegation_requests"
                " (request_id, company_id, source_studio_id, target_studio_id,"
                "  requested_by, status, decided_by, rejection_reason)"
                " VALUES (:request_id, :company_id, :source_studio_id,"
                "  :target_studio_id, :requested_by, :status,"
                "  :decided_by, :rejection_reason)"
            ),
            {
                "request_id": request.request_id,
                "company_id": str(request.company_id),
                "source_studio_id": str(request.source_studio_id),
                "target_studio_id": str(request.target_studio_id),
                "requested_by": request.requested_by,
                "status": request.status.value,
                "decided_by": request.decided_by,
                "rejection_reason": request.rejection_reason,
            },
        )
        self._session.flush()
        return request

    def get_by_id(self, request_id: str) -> DelegationRequest | None:
        row = self._session.execute(
            text(
                "SELECT request_id, company_id, source_studio_id,"
                " target_studio_id,"
                "       requested_by, status, decided_by, rejection_reason"
                " FROM delegation_requests WHERE request_id = :id"
            ),
            {"id": request_id},
        ).mappings().first()
        if row is None:
            return None
        return DelegationRequest(
            request_id=row["request_id"],
            company_id=CompanyId(row["company_id"]),
            source_studio_id=StudioId(row["source_studio_id"]),
            target_studio_id=StudioId(row["target_studio_id"]),
            requested_by=row["requested_by"],
            status=DelegationStatus(row["status"]),
            decided_by=row["decided_by"],
            rejection_reason=row["rejection_reason"],
        )

    def update_status(
        self,
        request_id: str,
        status: DelegationStatus,
        decided_by: str,
        rejection_reason: str | None = None,
    ) -> DelegationRequest:
        self._session.execute(
            text(
                "UPDATE delegation_requests"
                " SET status = :status, decided_by = :decided_by,"
                "     rejection_reason = :rejection_reason"
                " WHERE request_id = :request_id"
            ),
            {
                "status": status.value,
                "decided_by": decided_by,
                "rejection_reason": rejection_reason,
                "request_id": request_id,
            },
        )
        self._session.flush()
        updated = self.get_by_id(request_id)
        assert updated is not None
        return updated
