"""Studio repository interface.

Repository contracts in this module are storage-agnostic and represent the
minimum operations needed by application services.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from domain import Studio, StudioId


class AbstractStudioRepository(ABC):
    """Contract for Studio read/write operations."""

    @abstractmethod
    def list_all(self) -> list[Studio]:
        """Return all studios visible to the platform scope."""

    @abstractmethod
    def get_by_id(self, studio_id: StudioId) -> Studio | None:
        """Return Studio by ID or None when missing."""

    @abstractmethod
    def count_active_companies(self, studio_id: StudioId) -> int:
        """Return count of active companies attached to the studio."""

    @abstractmethod
    def archive(self, studio_id: StudioId) -> None:
        """Archive the target studio."""
