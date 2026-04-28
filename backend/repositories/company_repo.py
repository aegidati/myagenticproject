"""Company repository interface.

Repository contracts in this module are storage-agnostic and represent the
minimum operations needed by application services.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from domain import Company, CompanyId, StudioId


class AbstractCompanyRepository(ABC):
	"""Contract for Company read/write operations."""

	@abstractmethod
	def get_by_id(self, company_id: CompanyId) -> Company | None:
		"""Return Company by ID or None when missing."""

	@abstractmethod
	def reassign_to_studio(self, company_id: CompanyId, studio_id: StudioId) -> None:
		"""Move a Company under a different Studio."""
