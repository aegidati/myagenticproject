"""Observability subsystem: audit trail and domain events.

This package defines event boundaries for auditable domain operations
without prescribing persistence, transport, or external integration.

Public API
----------
Interfaces:
    AbstractAuditPublisher

Events:
    DelegationRequested
    DelegationAccepted
    DelegationRejected
    DelegationRevoked

Implementations:
    NoOpAuditPublisher
    InMemoryAuditPublisher
"""

from observability.events import (
    AbstractAuditPublisher,
    DelegationAccepted,
    DelegationRejected,
    DelegationRequested,
    DelegationRevoked,
    InMemoryAuditPublisher,
    NoOpAuditPublisher,
)

__all__ = [
    # interface
    "AbstractAuditPublisher",
    # events
    "DelegationRequested",
    "DelegationAccepted",
    "DelegationRejected",
    "DelegationRevoked",
    # implementations
    "NoOpAuditPublisher",
    "InMemoryAuditPublisher",
]
