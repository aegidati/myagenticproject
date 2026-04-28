"""Unit tests for the authentication/authorization skeleton (Issue #4).

Tests cover:
- JWT token encode/decode roundtrip and invalid token handling
- Fail-closed RBAC role and scope guards
- Header-based request context placeholder behavior
"""

import pytest
from fastapi import HTTPException

from auth.context import get_request_context
from auth.jwt_handler import JWTClaims, Role, decode_access_token, encode_access_token
from auth.rbac import RoleScope, ensure_roles, ensure_scope


class TestJwtHandler:
    def _claims(self, roles: list[Role], company_id: str | None = None) -> JWTClaims:
        return JWTClaims(
            user_id="user-1",
            studio_id="studio-1",
            current_company_id=company_id,
            roles=roles,
        )

    def test_encode_decode_roundtrip(self):
        claims = self._claims([Role.TENANT_OWNER], company_id="company-1")
        token = encode_access_token(claims)

        decoded = decode_access_token(token)

        assert decoded is not None
        assert decoded.user_id == claims.user_id
        assert decoded.studio_id == claims.studio_id
        assert decoded.current_company_id == claims.current_company_id
        assert decoded.roles == claims.roles
        assert decoded.exp is not None

    def test_decode_invalid_token_returns_none(self):
        assert decode_access_token("not-a-valid-jwt") is None


class TestRbacGuards:
    def _claims(self, roles: list[Role]) -> JWTClaims:
        return JWTClaims(user_id="user-1", studio_id="studio-1", roles=roles)

    def test_ensure_roles_allows_matching_role(self):
        claims = self._claims([Role.TENANT_ADMIN])

        ensure_roles(claims, {Role.TENANT_ADMIN, Role.TENANT_OWNER})

    def test_ensure_roles_rejects_when_missing(self):
        claims = self._claims([Role.TENANT_MEMBER])

        with pytest.raises(HTTPException) as exc:
            ensure_roles(claims, {Role.TENANT_ADMIN})

        assert exc.value.status_code == 403
        assert exc.value.detail == "Insufficient role permissions"

    def test_ensure_roles_rejects_empty_requirements(self):
        claims = self._claims([Role.TENANT_MEMBER])

        with pytest.raises(HTTPException) as exc:
            ensure_roles(claims, set())

        assert exc.value.status_code == 403
        assert exc.value.detail == "Missing authorization requirements"

    def test_ensure_scope_allows_matching_scope(self):
        claims = self._claims([Role.SUPERADMIN])

        ensure_scope(claims, RoleScope.PLATFORM)

    def test_ensure_scope_rejects_wrong_scope(self):
        claims = self._claims([Role.SUBTENANT_ADMIN])

        with pytest.raises(HTTPException) as exc:
            ensure_scope(claims, RoleScope.STUDIO)

        assert exc.value.status_code == 403
        assert exc.value.detail == "Missing studio scope permissions"


class TestHeaderRequestContext:
    def test_get_request_context_from_headers(self):
        claims = get_request_context(
            x_user_id="user-1",
            x_studio_id="studio-1",
            x_company_id="company-1",
            x_roles="TENANT_OWNER,SUBTENANT_ADMIN",
        )

        assert claims.user_id == "user-1"
        assert claims.studio_id == "studio-1"
        assert claims.current_company_id == "company-1"
        assert claims.roles == [Role.TENANT_OWNER, Role.SUBTENANT_ADMIN]

    def test_get_request_context_requires_user_and_studio(self):
        with pytest.raises(HTTPException) as exc:
            get_request_context(x_user_id=None, x_studio_id=None, x_company_id=None, x_roles=None)

        assert exc.value.status_code == 401
        assert exc.value.detail == "Missing required auth context headers"

    def test_get_request_context_rejects_invalid_role(self):
        with pytest.raises(HTTPException) as exc:
            get_request_context(
                x_user_id="user-1",
                x_studio_id="studio-1",
                x_company_id=None,
                x_roles="TENANT_OWNER,NOT_A_ROLE",
            )

        assert exc.value.status_code == 400
        assert exc.value.detail == "Invalid role in X-Roles header: NOT_A_ROLE"