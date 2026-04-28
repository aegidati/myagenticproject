"""Integration tests for RequestContext propagation (Issue #5).

Tests cover:
- ``RequestContext.from_jwt_claims`` builds correctly from JWTClaims
- Scope resolution for all three domain levels
- FastAPI endpoint can inject RequestContext via ``get_context``
- Fail-closed: missing auth headers → 401
"""

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from auth.jwt_handler import JWTClaims, Role, encode_access_token
from context import RequestContext, RequestScope, get_context
from main import create_app


# ---------------------------------------------------------------------------
# Unit tests – RequestContext model
# ---------------------------------------------------------------------------


class TestRequestContextFromClaims:
    def _claims(
        self,
        roles: list[Role],
        company_id: str | None = None,
        studio_id: str | None = "s-1",
    ) -> JWTClaims:
        return JWTClaims(
            user_id="u-1",
            studio_id=studio_id,
            current_company_id=company_id,
            roles=roles,
        )

    def test_superadmin_yields_platform_scope(self):
        ctx = RequestContext.from_jwt_claims(
            self._claims([Role.SUPERADMIN], studio_id=None)
        )
        assert ctx.scope == RequestScope.PLATFORM
        assert ctx.is_platform is True
        assert ctx.is_studio is False
        assert ctx.is_company is False
        assert ctx.studio_id is None

    def test_tenant_owner_yields_studio_scope(self):
        ctx = RequestContext.from_jwt_claims(self._claims([Role.TENANT_OWNER]))
        assert ctx.scope == RequestScope.STUDIO
        assert ctx.is_studio is True

    def test_tenant_member_yields_studio_scope(self):
        ctx = RequestContext.from_jwt_claims(
            self._claims([Role.TENANT_MEMBER])
        )
        assert ctx.scope == RequestScope.STUDIO

    def test_subtenant_only_yields_company_scope(self):
        ctx = RequestContext.from_jwt_claims(
            self._claims([Role.SUBTENANT_MEMBER], company_id="c-1")
        )
        assert ctx.scope == RequestScope.COMPANY
        assert ctx.is_company is True
        assert ctx.company_id == "c-1"

    def test_mixed_studio_and_company_roles_yields_studio(self):
        """Mixed studio+company roles are resolved as studio scope."""
        ctx = RequestContext.from_jwt_claims(
            self._claims([Role.TENANT_MEMBER, Role.SUBTENANT_ADMIN])
        )
        assert ctx.scope == RequestScope.STUDIO

    def test_identity_fields_propagated(self):
        claims = self._claims([Role.TENANT_ADMIN], company_id="c-42")
        ctx = RequestContext.from_jwt_claims(claims)
        assert ctx.user_id == "u-1"
        assert ctx.studio_id == "s-1"
        assert ctx.company_id == "c-42"
        assert Role.TENANT_ADMIN in ctx.roles

    def test_context_is_frozen(self):
        ctx = RequestContext.from_jwt_claims(self._claims([Role.SUPERADMIN]))
        with pytest.raises(Exception):
            ctx.user_id = "tampered"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Integration test – FastAPI endpoint injection via Depends(get_context)
# ---------------------------------------------------------------------------


@pytest.fixture()
def app_with_ctx_route():
    """Minimal app with a /me endpoint that requires context injection."""
    app = create_app()

    @app.get("/me")
    def me(ctx: RequestContext = Depends(get_context)):
        return {"user_id": ctx.user_id, "scope": ctx.scope.value}

    return app


@pytest.fixture()
def client(app_with_ctx_route):
    return TestClient(app_with_ctx_route, raise_server_exceptions=True)


def _jwt_headers(
    roles: list[Role],
    company_id: str | None = None,
) -> dict[str, str]:
    claims = JWTClaims(
        user_id="user-abc",
        studio_id="studio-xyz" if Role.SUPERADMIN not in roles else None,
        current_company_id=company_id,
        roles=roles,
    )
    token = encode_access_token(claims)
    return {
        "Authorization": f"Bearer {token}",
    }


def test_endpoint_injects_platform_context(client):
    resp = client.get("/me", headers=_jwt_headers([Role.SUPERADMIN]))
    assert resp.status_code == 200
    data = resp.json()
    assert data["user_id"] == "user-abc"
    assert data["scope"] == RequestScope.PLATFORM.value


def test_endpoint_injects_studio_context(client):
    resp = client.get("/me", headers=_jwt_headers([Role.TENANT_OWNER]))
    assert resp.status_code == 200
    assert resp.json()["scope"] == RequestScope.STUDIO.value


def test_endpoint_injects_company_context(client):
    resp = client.get(
        "/me",
        headers=_jwt_headers([Role.SUBTENANT_ADMIN], company_id="c-99"),
    )
    assert resp.status_code == 200
    assert resp.json()["scope"] == RequestScope.COMPANY.value


def test_missing_auth_headers_returns_401(client):
    resp = client.get("/me")
    assert resp.status_code == 401
