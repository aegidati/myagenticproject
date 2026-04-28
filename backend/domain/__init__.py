"""
Domain layer: Pure business logic and entities.

This layer is database-agnostic and framework-agnostic.
Entities define the 3-level model: Platform / Studio / Company.

Public API
----------
Import from ``domain`` or ``domain.models``:

    from domain import Platform, Studio, Company
    from domain import StudioType, CompanyStatus, BillingMode
"""

from domain.models import (
    BillingMode,
    Company,
    CompanyId,
    CompanyStatus,
    OnboardingMode,
    Platform,
    PlatformId,
    Studio,
    StudioId,
    StudioStatus,
    StudioType,
    UserId,
)

__all__ = [
    "Platform",
    "Studio",
    "Company",
    "PlatformId",
    "StudioId",
    "CompanyId",
    "UserId",
    "StudioType",
    "StudioStatus",
    "BillingMode",
    "CompanyStatus",
    "OnboardingMode",
]
