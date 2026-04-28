"""RBAC authorization skeleton with explicit scope separation."""

from enum import Enum
from typing import Protocol

from fastapi import HTTPException, status

from auth.jwt_handler import Role


class SupportsRoles(Protocol):
    roles: list[Role]


class RoleScope(str, Enum):
    """Logical scopes in the 3-level model."""

    PLATFORM = "PLATFORM"
    STUDIO = "STUDIO"
    COMPANY = "COMPANY"


ROLE_SCOPE: dict[Role, RoleScope] = {
    Role.SUPERADMIN: RoleScope.PLATFORM,
    Role.TENANT_OWNER: RoleScope.STUDIO,
    Role.TENANT_ADMIN: RoleScope.STUDIO,
    Role.TENANT_MEMBER: RoleScope.STUDIO,
    Role.SUBTENANT_ADMIN: RoleScope.COMPANY,
    Role.SUBTENANT_MEMBER: RoleScope.COMPANY,
}


def has_any_role(claims: SupportsRoles, required_roles: set[Role]) -> bool:
    """Return True only if at least one required role is present."""
    return any(role in required_roles for role in claims.roles)


def ensure_roles(claims: SupportsRoles, required_roles: set[Role]) -> None:
    """Fail closed when required roles are not present."""
    if not required_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing authorization requirements",
        )
    if not has_any_role(claims, required_roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient role permissions",
        )


def ensure_scope(claims: SupportsRoles, required_scope: RoleScope) -> None:
    """Require at least one role from the requested scope."""
    scoped_roles = {
        role for role in claims.roles if ROLE_SCOPE.get(role) == required_scope
    }
    if not scoped_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing {required_scope.value.lower()} scope permissions",
        )


def ensure_superadmin(claims: SupportsRoles) -> None:
    """Require a platform-level SUPERADMIN role."""
    ensure_roles(claims, {Role.SUPERADMIN})
