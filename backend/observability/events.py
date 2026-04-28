"""Domain events and audit boundaries for the delegation workflow.

This module encodes observable business actions as immutable event objects,
with minimal but sufficient metadata for auditing, compliance, and monitoring.

Event design follows these rules:
- Events are frozen dataclasses (immutable)
- Event names are explicit and past-tense
- Events include only non-sensitive metadata:
  * event_id: unique event identifier
  * occurred_at: UTC timestamp when the event was produced
  * actor: user ID or system identifier triggering the event
  * request_id: delegation request identifier
  * company_id: the Company being delegated
  * source_studio_id: original owner Studio
  * target_studio_id: destination provider Studio
- Events NEVER include sensitive user data, emails, or PII

Audit Publisher Pattern
-----------------------
The ``AbstractAuditPublisher`` interface allows application services to emit
events *only through this boundary*. Concrete implementations (e.g. logging
to ELK, sending to message bus, storing in DB) are pluggable and never
block business workflows.

Reference: Issue #13 (Audit Trail & Domain Events for Delegation Workflow).
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone

from domain.value_objects import CompanyId, StudioId


# ---------------------------------------------------------------------------
# Domain events
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DelegationRequested:
	"""Fired when a delegation request is created.

	Signals that a Studio user has initiated a request to transfer a
	Company from one Studio to a provider Studio.

	Attributes
	----------
	event_id:
		Unique identifier for this event (e.g. UUID).
	occurred_at:
		UTC timestamp when this event was produced.
	actor:
		User ID or system identifier that triggered the event.
	request_id:
		The delegation request identifier.
	company_id:
		The Company being delegated.
	source_studio_id:
		The Studio currently owning the Company.
	target_studio_id:
		The provider Studio receiving the delegation request.
	"""

	event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
	occurred_at: datetime = field(
		default_factory=lambda: datetime.now(timezone.utc)
	)
	actor: str = ""
	request_id: str = ""
	company_id: CompanyId = field(default_factory=lambda: CompanyId(""))
	source_studio_id: StudioId = field(default_factory=lambda: StudioId(""))
	target_studio_id: StudioId = field(default_factory=lambda: StudioId(""))


@dataclass(frozen=True)
class DelegationAccepted:
	"""Fired when a delegation request is accepted.

	Signals that a provider Studio user has approved the transfer.
	The Company is now owned by the target Studio.

	Attributes
	----------
	event_id:
		Unique identifier for this event (e.g. UUID).
	occurred_at:
		UTC timestamp when this event was produced.
	actor:
		User ID or system identifier that triggered the event.
	request_id:
		The delegation request identifier.
	company_id:
		The Company that was transferred.
	source_studio_id:
		The Studio that previously owned the Company (may be archived).
	target_studio_id:
		The provider Studio now owning the Company.
	"""

	event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
	occurred_at: datetime = field(
		default_factory=lambda: datetime.now(timezone.utc)
	)
	actor: str = ""
	request_id: str = ""
	company_id: CompanyId = field(default_factory=lambda: CompanyId(""))
	source_studio_id: StudioId = field(default_factory=lambda: StudioId(""))
	target_studio_id: StudioId = field(default_factory=lambda: StudioId(""))


@dataclass(frozen=True)
class DelegationRejected:
	"""Fired when a delegation request is rejected.

	Signals that a provider Studio user has declined the transfer.
	The Company remains with the source Studio.

	Attributes
	----------
	event_id:
		Unique identifier for this event (e.g. UUID).
	occurred_at:
		UTC timestamp when this event was produced.
	actor:
		User ID or system identifier that triggered the event.
	request_id:
		The delegation request identifier.
	company_id:
		The Company (not transferred).
	source_studio_id:
		The Studio still owning the Company.
	target_studio_id:
		The provider Studio that rejected the request.
	rejection_reason:
		Optional reason code or message (no sensitive data).
	"""

	event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
	occurred_at: datetime = field(
		default_factory=lambda: datetime.now(timezone.utc)
	)
	actor: str = ""
	request_id: str = ""
	company_id: CompanyId = field(default_factory=lambda: CompanyId(""))
	source_studio_id: StudioId = field(default_factory=lambda: StudioId(""))
	target_studio_id: StudioId = field(default_factory=lambda: StudioId(""))
	rejection_reason: str | None = None


@dataclass(frozen=True)
class DelegationRevoked:
	"""Fired when a pending delegation request is revoked.

	Signals that the source Studio has canceled a pending delegation
	request before it was accepted or rejected.

	Attributes
	----------
	event_id:
		Unique identifier for this event (e.g. UUID).
	occurred_at:
		UTC timestamp when this event was produced.
	actor:
		User ID or system identifier that triggered the event.
	request_id:
		The delegation request identifier.
	company_id:
		The Company (request revoked before transfer).
	source_studio_id:
		The Studio that revoked the request.
	target_studio_id:
		The provider Studio that would have received the Company.
	"""

	event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
	occurred_at: datetime = field(
		default_factory=lambda: datetime.now(timezone.utc)
	)
	actor: str = ""
	request_id: str = ""
	company_id: CompanyId = field(default_factory=lambda: CompanyId(""))
	source_studio_id: StudioId = field(default_factory=lambda: StudioId(""))
	target_studio_id: StudioId = field(default_factory=lambda: StudioId(""))


# Type alias for event union
DelegationEvent = (
	DelegationRequested
	| DelegationAccepted
	| DelegationRejected
	| DelegationRevoked
)


# ---------------------------------------------------------------------------
# Audit publisher interface and implementations
# ---------------------------------------------------------------------------


class AbstractAuditPublisher(ABC):
	"""Contract for receiving and processing domain events.

	Implementations of this interface handle event emission from application
	services. Concrete implementations may log, persist, send to message bus,
	or silently drop events.

	The critical invariant: **Publisher MUST NEVER raise an exception that
	blocks the business workflow**. If publishing fails, it MUST be logged
	at most but MUST NOT prevent the domain operation from completing.
	"""

	@abstractmethod
	def publish(self, event: DelegationEvent) -> None:
		"""Receive and handle a domain event.

		Implementations MUST handle all DelegationEvent subtypes.
		Implementations MUST NOT raise exceptions that propagate to
		the domain service.

		Parameters
		----------
		event:
			The domain event to publish.
		"""


class NoOpAuditPublisher(AbstractAuditPublisher):
	"""Silent no-op publisher for template / testing phase.

	Accepts all events but takes no action.  Used when audit infrastructure
	is not yet available or during development.
	"""

	def publish(self, event: DelegationEvent) -> None:
		"""Accept and discard the event."""
		pass


class InMemoryAuditPublisher(AbstractAuditPublisher):
	"""In-memory event collector for testing and observability.

	Stores all emitted events in a list. Useful for:
	- Unit tests that verify event emission
	- Development-phase observability without external infrastructure
	- Debugging event order and content

	Attributes
	----------
	events:
		List of all events received via ``publish()``.
	"""

	def __init__(self) -> None:
		self._events: list[DelegationEvent] = []

	@property
	def events(self) -> list[DelegationEvent]:
		"""Return the list of collected events."""
		return self._events.copy()

	def publish(self, event: DelegationEvent) -> None:
		"""Collect the event in memory."""
		self._events.append(event)
