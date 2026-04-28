"""Company delegation workflow.

Rules implemented from ADR-007:
- Explicit request is required.
- Explicit acceptance is required.
- On acceptance Company is transferred to provider Studio.
- Users from STUDIO_SELF are remapped to Company roles only.
- Old STUDIO_SELF is archived when left with zero companies.
- Billing re-evaluation is triggered after transfer.

The workflow runs under an explicit transaction boundary to avoid partial
business states.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Callable, TypeVar

from auth.jwt_handler import Role
from domain import CompanyId, StudioId, StudioType
from observability.events import (
	AbstractAuditPublisher,
	DelegationAccepted,
	DelegationRejected,
	DelegationRequested,
)
from repositories.company_repo import AbstractCompanyRepository
from repositories.studio_repo import AbstractStudioRepository

T = TypeVar("T")


class DelegationStatus(str, Enum):
	"""Lifecycle status of a delegation request."""

	PENDING = "PENDING"
	ACCEPTED = "ACCEPTED"
	REJECTED = "REJECTED"


@dataclass(frozen=True)
class DelegationRequest:
	"""Delegation intent from source Studio to target provider Studio."""

	request_id: str
	company_id: CompanyId
	source_studio_id: StudioId
	target_studio_id: StudioId
	requested_by: str
	status: DelegationStatus = DelegationStatus.PENDING
	decided_by: str | None = None
	rejection_reason: str | None = None


class DelegationError(Exception):
	"""Base delegation workflow error."""


class DelegationRequestNotFoundError(DelegationError):
	"""Delegation request does not exist."""


class DelegationAlreadyProcessedError(DelegationError):
	"""Delegation request is no longer pending."""


class CompanyNotFoundError(DelegationError):
	"""Company does not exist."""


class CompanyArchivedError(DelegationError):
	"""Company is archived and cannot be delegated."""


class StudioNotFoundError(DelegationError):
	"""Studio does not exist."""


class InvalidTargetStudioError(DelegationError):
	"""Target Studio is not a valid active provider."""


class CompanyStudioMismatchError(DelegationError):
	"""Company is no longer attached to expected source Studio."""


class AbstractDelegationRequestRepository(ABC):
	"""Persistence contract for delegation requests."""

	@abstractmethod
	def create(self, request: DelegationRequest) -> DelegationRequest:
		"""Persist a new delegation request."""

	@abstractmethod
	def get_by_id(self, request_id: str) -> DelegationRequest | None:
		"""Return request by ID or None when missing."""

	@abstractmethod
	def update_status(
		self,
		request_id: str,
		status: DelegationStatus,
		decided_by: str,
		rejection_reason: str | None = None,
	) -> DelegationRequest:
		"""Transition request to a final status."""


class AbstractUserRoleMigrationService(ABC):
	"""Service contract for post-transfer role remapping."""

	@abstractmethod
	def remap_self_studio_users_to_company_roles(
		self,
		source_studio_id: StudioId,
		company_id: CompanyId,
		company_roles: tuple[Role, Role],
	) -> None:
		"""Move self-studio users to company-level roles only."""


class AbstractBillingReevaluationHook(ABC):
	"""Hook contract to trigger billing re-evaluation after transfer."""

	@abstractmethod
	def request_re_evaluation(self, studio_id: StudioId, company_id: CompanyId) -> None:
		"""Request billing anchor and entitlements re-evaluation."""


class AbstractTransactionManager(ABC):
	"""Transaction boundary contract for no-partial-state semantics."""

	@abstractmethod
	def run_in_transaction(self, operation: Callable[[], T]) -> T:
		"""Execute operation atomically or rollback on failure."""


class DelegationWorkflowService:
	"""Application service implementing Company -> Studio delegation workflow."""

	COMPANY_TARGET_ROLES: tuple[Role, Role] = (
		Role.SUBTENANT_ADMIN,
		Role.SUBTENANT_MEMBER,
	)

	def __init__(
		self,
		company_repo: AbstractCompanyRepository,
		studio_repo: AbstractStudioRepository,
		delegation_repo: AbstractDelegationRequestRepository,
		role_migration_service: AbstractUserRoleMigrationService,
		billing_hook: AbstractBillingReevaluationHook,
		transaction_manager: AbstractTransactionManager,
		audit_publisher: AbstractAuditPublisher | None = None,
	) -> None:
		self._company_repo = company_repo
		self._studio_repo = studio_repo
		self._delegation_repo = delegation_repo
		self._role_migration_service = role_migration_service
		self._billing_hook = billing_hook
		self._tx = transaction_manager
		self._audit_publisher = audit_publisher

	def request_delegation(
		self,
		request_id: str,
		company_id: CompanyId,
		source_studio_id: StudioId,
		target_studio_id: StudioId,
		requested_by: str,
	) -> DelegationRequest:
		"""Create a delegation request after validating current boundaries."""
		company = self._company_repo.get_by_id(company_id)
		if company is None:
			raise CompanyNotFoundError(f"Company not found: {company_id}")
		if company.is_archived:
			raise CompanyArchivedError(f"Company is archived: {company_id}")
		if company.studio_id != source_studio_id:
			raise CompanyStudioMismatchError(
				"Company does not belong to the declared source studio"
			)

		target_studio = self._studio_repo.get_by_id(target_studio_id)
		if target_studio is None:
			raise StudioNotFoundError(f"Target studio not found: {target_studio_id}")
		if (not target_studio.is_provider) or (not target_studio.is_active):
			raise InvalidTargetStudioError(
				"Delegation target must be an active STUDIO_PROVIDER"
			)

		request = DelegationRequest(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by=requested_by,
			status=DelegationStatus.PENDING,
		)
		created = self._delegation_repo.create(request)
		if self._audit_publisher is not None:
			try:
				event = DelegationRequested(
					actor=requested_by,
					request_id=created.request_id,
					company_id=created.company_id,
					source_studio_id=created.source_studio_id,
					target_studio_id=created.target_studio_id,
				)
				self._audit_publisher.publish(event)
			except Exception:
				pass  # Audit publisher failure must not block the workflow
		return created

	def accept_delegation(self, request_id: str, accepted_by: str) -> DelegationRequest:
		"""Accept and execute a pending delegation request atomically."""

		def _operation() -> DelegationRequest:
			request = self._delegation_repo.get_by_id(request_id)
			if request is None:
				raise DelegationRequestNotFoundError(
					f"Delegation request not found: {request_id}"
				)
			if request.status != DelegationStatus.PENDING:
				raise DelegationAlreadyProcessedError(
					f"Delegation request is already {request.status.value}"
				)

			company = self._company_repo.get_by_id(request.company_id)
			if company is None:
				raise CompanyNotFoundError(f"Company not found: {request.company_id}")
			if company.is_archived:
				raise CompanyArchivedError(f"Company is archived: {request.company_id}")
			if company.studio_id != request.source_studio_id:
				raise CompanyStudioMismatchError(
					"Company does not belong to request source studio"
				)

			source_studio = self._studio_repo.get_by_id(request.source_studio_id)
			if source_studio is None:
				raise StudioNotFoundError(
					f"Source studio not found: {request.source_studio_id}"
				)

			target_studio = self._studio_repo.get_by_id(request.target_studio_id)
			if target_studio is None:
				raise StudioNotFoundError(
					f"Target studio not found: {request.target_studio_id}"
				)
			if (not target_studio.is_provider) or (not target_studio.is_active):
				raise InvalidTargetStudioError(
					"Delegation target must be an active STUDIO_PROVIDER"
				)

			self._company_repo.reassign_to_studio(request.company_id, request.target_studio_id)
			self._role_migration_service.remap_self_studio_users_to_company_roles(
				source_studio_id=request.source_studio_id,
				company_id=request.company_id,
				company_roles=self.COMPANY_TARGET_ROLES,
			)

			remaining_companies = self._studio_repo.count_active_companies(
				request.source_studio_id
			)
			if source_studio.studio_type == StudioType.SELF and remaining_companies == 0:
				self._studio_repo.archive(request.source_studio_id)

			self._billing_hook.request_re_evaluation(
				studio_id=request.target_studio_id,
				company_id=request.company_id,
			)

			updated = self._delegation_repo.update_status(
				request_id=request.request_id,
				status=DelegationStatus.ACCEPTED,
				decided_by=accepted_by,
			)
			if self._audit_publisher is not None:
				try:
					event = DelegationAccepted(
						actor=accepted_by,
						request_id=updated.request_id,
						company_id=updated.company_id,
						source_studio_id=updated.source_studio_id,
						target_studio_id=updated.target_studio_id,
					)
					self._audit_publisher.publish(event)
				except Exception:
					pass  # Audit publisher failure must not block the workflow
			return updated

		return self._tx.run_in_transaction(_operation)

	def reject_delegation(
		self,
		request_id: str,
		rejected_by: str,
		reason: str | None = None,
	) -> DelegationRequest:
		"""Reject a pending delegation request."""
		request = self._delegation_repo.get_by_id(request_id)
		if request is None:
			raise DelegationRequestNotFoundError(
				f"Delegation request not found: {request_id}"
			)
		if request.status != DelegationStatus.PENDING:
			raise DelegationAlreadyProcessedError(
				f"Delegation request is already {request.status.value}"
			)

		updated = self._delegation_repo.update_status(
			request_id=request.request_id,
			status=DelegationStatus.REJECTED,
			decided_by=rejected_by,
			rejection_reason=reason,
		)
		if self._audit_publisher is not None:
			try:
				event = DelegationRejected(
					actor=rejected_by,
					request_id=updated.request_id,
					company_id=updated.company_id,
					source_studio_id=updated.source_studio_id,
					target_studio_id=updated.target_studio_id,
					rejection_reason=updated.rejection_reason,
				)
				self._audit_publisher.publish(event)
			except Exception:
				pass  # Audit publisher failure must not block the workflow
		return updated
