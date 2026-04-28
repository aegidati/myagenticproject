"""Domain layer models and interfaces.

This module re-exports all core domain entities and value objects
so that application and infrastructure layers can import from a
single location::

    from domain.models import Platform, Studio, Company
    from domain.models import StudioType, CompanyStatus, BillingMode
"""

from domain.company import Company
from domain.platform import Platform
from domain.studio import Studio
from domain.value_objects import (
    BillingMode,
    CompanyId,
    CompanyStatus,
    OnboardingMode,
    PlatformId,
    StudioId,
    StudioStatus,
    StudioType,
    UserId,
)

__all__ = [
    # entities
    "Platform",
    "Studio",
    "Company",
    # value-object IDs
    "PlatformId",
    "StudioId",
    "CompanyId",
    "UserId",
    # enums
    "StudioType",
    "StudioStatus",
    "BillingMode",
    "CompanyStatus",
    "OnboardingMode",
]
