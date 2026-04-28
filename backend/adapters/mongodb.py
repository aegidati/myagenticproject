"""MongoDB adapter implementations using pymongo."""

from __future__ import annotations

from pymongo.database import Database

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


class MongoCompanyRepository(AbstractCompanyRepository):
    """Company repository backed by a MongoDB database via pymongo."""

    def __init__(self, db: Database) -> None:
        self._col = db["companies"]

    def get_by_id(self, company_id: CompanyId) -> Company | None:
        doc = self._col.find_one({"_id": str(company_id)})
        if doc is None:
            return None
        return Company(
            company_id=CompanyId(doc["_id"]),
            studio_id=StudioId(doc["studio_id"]),
            name=doc["name"],
            status=CompanyStatus(doc["status"]),
            billing_mode=BillingMode(doc["billing_mode"]),
            onboarding_mode=OnboardingMode(doc["onboarding_mode"]),
            vat_number=doc.get("vat_number"),
            fiscal_code=doc.get("fiscal_code"),
            created_at=doc["created_at"],
        )

    def reassign_to_studio(
        self,
        company_id: CompanyId,
        studio_id: StudioId,
    ) -> None:
        self._col.update_one(
            {"_id": str(company_id)},
            {"$set": {"studio_id": str(studio_id)}},
        )


class MongoStudioRepository(AbstractStudioRepository):
    """Studio repository backed by a MongoDB database via pymongo."""

    def __init__(self, db: Database) -> None:
        self._studios = db["studios"]
        self._companies = db["companies"]

    def list_all(self) -> list[Studio]:
        docs = self._studios.find({})
        return [
            Studio(
                studio_id=StudioId(doc["_id"]),
                platform_id=PlatformId(doc["platform_id"]),
                name=doc["name"],
                studio_type=StudioType(doc["studio_type"]),
                status=StudioStatus(doc["status"]),
                created_at=doc["created_at"],
            )
            for doc in docs
        ]

    def get_by_id(self, studio_id: StudioId) -> Studio | None:
        doc = self._studios.find_one({"_id": str(studio_id)})
        if doc is None:
            return None
        return Studio(
            studio_id=StudioId(doc["_id"]),
            platform_id=PlatformId(doc["platform_id"]),
            name=doc["name"],
            studio_type=StudioType(doc["studio_type"]),
            status=StudioStatus(doc["status"]),
            created_at=doc["created_at"],
        )

    def count_active_companies(self, studio_id: StudioId) -> int:
        return self._companies.count_documents(
            {"studio_id": str(studio_id), "status": {"$ne": "ARCHIVED"}}
        )

    def archive(self, studio_id: StudioId) -> None:
        self._studios.update_one(
            {"_id": str(studio_id)},
            {"$set": {"status": "ARCHIVED"}},
        )


class MongoDelegationRequestRepository(AbstractDelegationRequestRepository):
    """Delegation request repository backed by MongoDB via pymongo."""

    def __init__(self, db: Database) -> None:
        self._col = db["delegation_requests"]

    def create(self, request: DelegationRequest) -> DelegationRequest:
        self._col.insert_one(
            {
                "_id": request.request_id,
                "company_id": str(request.company_id),
                "source_studio_id": str(request.source_studio_id),
                "target_studio_id": str(request.target_studio_id),
                "requested_by": request.requested_by,
                "status": request.status.value,
                "decided_by": request.decided_by,
                "rejection_reason": request.rejection_reason,
            }
        )
        return request

    def get_by_id(self, request_id: str) -> DelegationRequest | None:
        doc = self._col.find_one({"_id": request_id})
        if doc is None:
            return None
        return DelegationRequest(
            request_id=doc["_id"],
            company_id=CompanyId(doc["company_id"]),
            source_studio_id=StudioId(doc["source_studio_id"]),
            target_studio_id=StudioId(doc["target_studio_id"]),
            requested_by=doc["requested_by"],
            status=DelegationStatus(doc["status"]),
            decided_by=doc.get("decided_by"),
            rejection_reason=doc.get("rejection_reason"),
        )

    def update_status(
        self,
        request_id: str,
        status: DelegationStatus,
        decided_by: str,
        rejection_reason: str | None = None,
    ) -> DelegationRequest:
        self._col.update_one(
            {"_id": request_id},
            {
                "$set": {
                    "status": status.value,
                    "decided_by": decided_by,
                    "rejection_reason": rejection_reason,
                }
            },
        )
        updated = self.get_by_id(request_id)
        assert updated is not None
        return updated
