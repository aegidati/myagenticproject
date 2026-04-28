"""Trial enforcement contracts and limits.

This module encodes the trial-tier hard limits defined in ADR-005 as an
immutable value object (``TrialLimits``) and an abstract enforcer
interface (``AbstractTrialEnforcer``).

Design rationale
----------------
Trial enforcement is kept separate from ``AbstractUsageLimitEvaluator``
(which covers paid-plan limits) because:

1. Trial limits are fixed per the ADR and change only via an ADR
   amendment — they are not configurable per Studio.
2. Trial enforcement is applied *before* mutation at the application
   layer, not during billing reconciliation.
3. Separating the two contracts allows each to evolve independently.

Reference: ADR-005.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from domain.value_objects import CompanyId, StudioId


@dataclass(frozen=True)
class TrialLimits:
    """Hard limits that apply to Studios on a TRIAL plan (ADR-005).

    Slot counting includes both *active* and *invited* users.

    Attributes
    ----------
    max_companies:
        Maximum number of Companies a Trial Studio may hold.
    max_studio_users:
        Maximum number of Studio-level users (active + invited).
    max_company_users:
        Maximum number of users per Company (active + invited).
    """

    max_companies: int = 3
    max_studio_users: int = 2
    max_company_users: int = 2


# Singleton constant — use this throughout the codebase.
DEFAULT_TRIAL_LIMITS = TrialLimits()


class AbstractTrialEnforcer(ABC):
    """Contract for enforcing trial limits before mutating domain state.

    All check methods must raise ``TrialLimitExceededError`` (or a
    subclass) when the limit would be breached.  They MUST NOT mutate
    state.

    Implementations are responsible for counting both active and invited
    slots as prescribed by ADR-005.
    """

    @abstractmethod
    def check_can_add_company(self, studio_id: StudioId) -> None:
        """Raise if adding a Company would exceed the trial company limit."""

    @abstractmethod
    def check_can_add_studio_user(self, studio_id: StudioId) -> None:
        """Raise if adding a Studio user would exceed the trial user limit."""

    @abstractmethod
    def check_can_add_company_user(
        self, studio_id: StudioId, company_id: CompanyId
    ) -> None:
        """Raise if adding a Company user would exceed the trial user limit."""


class TrialLimitExceededError(Exception):
    """Raised when a trial-tier hard limit would be breached (ADR-005).

    Attributes
    ----------
    limit_type:
        Human-readable description of which limit was hit
        (e.g. 'max_companies', 'max_studio_users').
    current:
        The current count of occupied slots.
    maximum:
        The maximum allowed by the trial limits.
    """

    def __init__(self, limit_type: str, current: int, maximum: int) -> None:
        self.limit_type = limit_type
        self.current = current
        self.maximum = maximum
        super().__init__(
            f"Trial limit exceeded for '{limit_type}': "
            f"{current}/{maximum} slots used."
        )
