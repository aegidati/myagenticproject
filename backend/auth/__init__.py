"""
Authentication and RBAC module.

JWT validation, role-based authorization.
RBAC levels: SUPERADMIN, TENANT_*, SUBTENANT_*
"""

from auth.context import get_request_context
from auth.jwt_handler import (
    JWTClaims,
    Role,
    decode_access_token,
    encode_access_token,
)
from auth.rbac import RoleScope, ensure_roles, ensure_scope, ensure_superadmin

__all__ = [
    "JWTClaims",
    "Role",
    "RoleScope",
    "decode_access_token",
    "encode_access_token",
    "ensure_roles",
    "ensure_scope",
    "ensure_superadmin",
    "get_request_context",
]
