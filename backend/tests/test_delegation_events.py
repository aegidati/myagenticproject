"""Unit tests for delegation workflow events and audit trail (Issue #13).

Tests verify:
- Domain events are emitted after successful operations
- Event payloads contain expected identifiers only (no sensitive data)
- Events are not emitted for invalid or failed operations
- Business workflow succeeds even if audit publisher is no-op
- Event immutability
"""

from datetime import datetime, timezone

import pytest

from delegation.transfer import (
	AbstractBillingReevaluationHook,
	AbstractTransactionManager,
	AbstractUserRoleMigrationService,
	CompanyArchivedError,
	CompanyNotFoundError,
	CompanyStudioMismatchError,
	DelegationAlreadyProcessedError,
	DelegationRequestNotFoundError,
	DelegationStatus,
	DelegationWorkflowService,
	InvalidTargetStudioError,
	StudioNotFoundError,
)
from delegation.runtime import (
	InMemoryCompanyRepository,
	InMemoryDelegationRequestRepository,
	InMemoryStudioRepository,
	NoOpBillingReevaluationHook,
	NoOpRoleMigrationService,
	UnitOfWorkTransactionManager,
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
from domain.value_objects import UserId
from observability import (
	DelegationAccepted,
	DelegationRejected,
	DelegationRequested,
	InMemoryAuditPublisher,
	NoOpAuditPublisher,
)


# ---------------------------------------------------------------------------
# Test fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def setup_repos_and_service():
	"""Setup repositories and service with InMemoryAuditPublisher."""
	company_id = CompanyId("c-1")
	source_studio_id = StudioId("s-self")
	target_studio_id = StudioId("s-provider")

	companies = {
		company_id: Company(
			company_id=company_id,
			studio_id=source_studio_id,
			name="Test Company",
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

	return service, audit_publisher, (company_id, source_studio_id, target_studio_id)


# ---------------------------------------------------------------------------
# Tests: DelegationRequested event
# ---------------------------------------------------------------------------


class TestDelegationRequestedEvent:
	def test_event_emitted_on_successful_request(self, setup_repos_and_service):
		"""DelegationRequested event is emitted after successful request creation."""
		service, audit_publisher, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		request_id = "req-1"
		actor = "user-1"

		service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by=actor,
		)

		assert len(audit_publisher.events) == 1
		event = audit_publisher.events[0]
		assert isinstance(event, DelegationRequested)
		assert event.request_id == request_id
		assert event.actor == actor
		assert event.company_id == company_id
		assert event.source_studio_id == source_studio_id
		assert event.target_studio_id == target_studio_id

	def test_event_immutability(self, setup_repos_and_service):
		"""DelegationRequested event is immutable."""
		service, audit_publisher, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		service.request_delegation(
			request_id="req-1",
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)

		event = audit_publisher.events[0]
		with pytest.raises(Exception):
			event.actor = "tampered"  # type: ignore[misc]

	def test_no_event_on_invalid_company(self, setup_repos_and_service):
		"""No event is emitted when company is invalid."""
		service, audit_publisher, (_, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		with pytest.raises(CompanyNotFoundError):
			service.request_delegation(
				request_id="req-1",
				company_id=CompanyId("c-invalid"),
				source_studio_id=source_studio_id,
				target_studio_id=target_studio_id,
				requested_by="user-1",
			)

		assert len(audit_publisher.events) == 0

	def test_no_event_on_invalid_target_studio(self, setup_repos_and_service):
		"""No event is emitted when target studio is invalid."""
		service, audit_publisher, (company_id, source_studio_id, _) = (
			setup_repos_and_service
		)

		with pytest.raises(StudioNotFoundError):
			service.request_delegation(
				request_id="req-1",
				company_id=company_id,
				source_studio_id=source_studio_id,
				target_studio_id=StudioId("s-invalid"),
				requested_by="user-1",
			)

		assert len(audit_publisher.events) == 0

	def test_no_event_on_target_not_provider(self, setup_repos_and_service):
		"""No event is emitted when target studio is not a provider."""
		service, audit_publisher, (company_id, source_studio_id, _) = (
			setup_repos_and_service
		)

		with pytest.raises(InvalidTargetStudioError):
			service.request_delegation(
				request_id="req-1",
				company_id=company_id,
				source_studio_id=source_studio_id,
				target_studio_id=source_studio_id,  # SELF studio, not PROVIDER
				requested_by="user-1",
			)

		assert len(audit_publisher.events) == 0


# ---------------------------------------------------------------------------
# Tests: DelegationAccepted event
# ---------------------------------------------------------------------------


class TestDelegationAcceptedEvent:
	def test_event_emitted_on_successful_acceptance(self, setup_repos_and_service):
		"""DelegationAccepted event is emitted after successful acceptance."""
		service, audit_publisher, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		# First, create a delegation request
		request_id = "req-1"
		service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)

		audit_publisher._events.clear()  # Clear for this test

		# Accept the delegation
		actor = "user-2"
		service.accept_delegation(request_id=request_id, accepted_by=actor)

		assert len(audit_publisher.events) == 1
		event = audit_publisher.events[0]
		assert isinstance(event, DelegationAccepted)
		assert event.request_id == request_id
		assert event.actor == actor
		assert event.company_id == company_id
		assert event.source_studio_id == source_studio_id
		assert event.target_studio_id == target_studio_id

	def test_no_event_on_nonexistent_request(self, setup_repos_and_service):
		"""No event is emitted when delegation request does not exist."""
		service, audit_publisher, _ = setup_repos_and_service

		with pytest.raises(DelegationRequestNotFoundError):
			service.accept_delegation(request_id="req-invalid", accepted_by="user-1")

		assert len(audit_publisher.events) == 0

	def test_no_event_on_already_processed(self, setup_repos_and_service):
		"""No event is emitted when delegation is already processed."""
		service, audit_publisher, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		# Create and accept a delegation
		request_id = "req-1"
		service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)
		audit_publisher._events.clear()

		service.accept_delegation(request_id=request_id, accepted_by="user-2")
		audit_publisher._events.clear()

		# Try to accept again
		with pytest.raises(DelegationAlreadyProcessedError):
			service.accept_delegation(request_id=request_id, accepted_by="user-3")

		assert len(audit_publisher.events) == 0


# ---------------------------------------------------------------------------
# Tests: DelegationRejected event
# ---------------------------------------------------------------------------


class TestDelegationRejectedEvent:
	def test_event_emitted_on_successful_rejection(self, setup_repos_and_service):
		"""DelegationRejected event is emitted after successful rejection."""
		service, audit_publisher, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		# First, create a delegation request
		request_id = "req-1"
		service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)

		audit_publisher._events.clear()  # Clear for this test

		# Reject the delegation
		actor = "user-2"
		reason = "Not ready to migrate"
		service.reject_delegation(
			request_id=request_id, rejected_by=actor, reason=reason
		)

		assert len(audit_publisher.events) == 1
		event = audit_publisher.events[0]
		assert isinstance(event, DelegationRejected)
		assert event.request_id == request_id
		assert event.actor == actor
		assert event.company_id == company_id
		assert event.source_studio_id == source_studio_id
		assert event.target_studio_id == target_studio_id
		assert event.rejection_reason == reason

	def test_rejection_event_without_reason(self, setup_repos_and_service):
		"""DelegationRejected event can be emitted without a rejection reason."""
		service, audit_publisher, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		request_id = "req-1"
		service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)

		audit_publisher._events.clear()

		service.reject_delegation(
			request_id=request_id, rejected_by="user-2"  # No reason
		)

		assert len(audit_publisher.events) == 1
		event = audit_publisher.events[0]
		assert event.rejection_reason is None

	def test_no_event_on_already_processed_rejection(self, setup_repos_and_service):
		"""No event is emitted when rejecting an already-processed request."""
		service, audit_publisher, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		request_id = "req-1"
		service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)

		audit_publisher._events.clear()

		# Reject once
		service.reject_delegation(request_id=request_id, rejected_by="user-2")
		audit_publisher._events.clear()

		# Try to reject again
		with pytest.raises(DelegationAlreadyProcessedError):
			service.reject_delegation(request_id=request_id, rejected_by="user-3")

		assert len(audit_publisher.events) == 0


# ---------------------------------------------------------------------------
# Tests: Audit publisher behavior
# ---------------------------------------------------------------------------


class TestAuditPublisherBehavior:
	def test_workflow_succeeds_with_noop_publisher(self, setup_repos_and_service):
		"""Workflow succeeds even with a no-op audit publisher."""
		service, _, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		# Wire in a no-op publisher
		noop_publisher = NoOpAuditPublisher()
		service._audit_publisher = noop_publisher

		# Request should succeed
		request_id = "req-1"
		request = service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)
		assert request.request_id == request_id

		# Accept should succeed
		accepted = service.accept_delegation(request_id=request_id, accepted_by="user-2")
		assert accepted.status == DelegationStatus.ACCEPTED

	def test_workflow_succeeds_with_failing_publisher(self, setup_repos_and_service):
		"""Workflow succeeds even if audit publisher raises an exception."""

		class FailingAuditPublisher:
			def publish(self, event):
				raise RuntimeError("Publisher failure (intentional)")

		service, _, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		# Wire in a failing publisher
		failing_publisher = FailingAuditPublisher()  # type: ignore[assignment]
		service._audit_publisher = failing_publisher

		# Request should still succeed
		request_id = "req-1"
		request = service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)
		assert request.request_id == request_id

	def test_in_memory_publisher_collects_all_events(self, setup_repos_and_service):
		"""InMemoryAuditPublisher collects all emitted events."""
		service, audit_publisher, (company_id, source_studio_id, target_studio_id) = (
			setup_repos_and_service
		)

		# Perform multiple operations
		request_id = "req-1"
		service.request_delegation(
			request_id=request_id,
			company_id=company_id,
			source_studio_id=source_studio_id,
			target_studio_id=target_studio_id,
			requested_by="user-1",
		)

		service.accept_delegation(request_id=request_id, accepted_by="user-2")

		assert len(audit_publisher.events) == 2
		assert isinstance(audit_publisher.events[0], DelegationRequested)
		assert isinstance(audit_publisher.events[1], DelegationAccepted)

	def test_in_memory_publisher_events_property_returns_copy(self):
		"""InMemoryAuditPublisher.events property returns a copy."""
		publisher = InMemoryAuditPublisher()

		event = DelegationRequested(
			actor="user-1",
			request_id="req-1",
			company_id=CompanyId("c-1"),
			source_studio_id=StudioId("s-1"),
			target_studio_id=StudioId("s-2"),
		)
		publisher.publish(event)

		events1 = publisher.events
		events1.clear()  # This should not affect the internal state

		events2 = publisher.events
		assert len(events2) == 1  # Internal state unchanged
