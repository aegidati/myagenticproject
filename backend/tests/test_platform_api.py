"""Integration tests for platform SUPERADMIN endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from auth.jwt_handler import JWTClaims, Role, encode_access_token
from main import create_app


def _auth_header(
    roles: list[Role],
    studio_id: str | None = None,
) -> dict[str, str]:
    token = encode_access_token(
        JWTClaims(
            user_id="u-platform",
            studio_id=studio_id,
            roles=roles,
        )
    )
    return {"Authorization": f"Bearer {token}"}


def test_platform_me_allows_superadmin_without_studio_context() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get(
        "/platform/me",
        headers=_auth_header([Role.SUPERADMIN], studio_id=None),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["scope"] == "PLATFORM"
    assert body["roles"] == ["SUPERADMIN"]


def test_platform_studios_allows_superadmin() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get(
        "/platform/studios",
        headers=_auth_header([Role.SUPERADMIN], studio_id=None),
    )

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert len(body) >= 1


def test_platform_studio_detail_allows_superadmin() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get(
        "/platform/studios/s-self",
        headers=_auth_header([Role.SUPERADMIN], studio_id=None),
    )

    assert response.status_code == 200
    assert response.json()["studio_id"] == "s-self"


def test_platform_studio_detail_returns_404_when_missing() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get(
        "/platform/studios/missing",
        headers=_auth_header([Role.SUPERADMIN], studio_id=None),
    )

    assert response.status_code == 404


def test_platform_endpoints_reject_non_superadmin() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get(
        "/platform/me",
        headers=_auth_header([Role.TENANT_OWNER], studio_id="s-self"),
    )

    assert response.status_code == 403


def test_platform_endpoints_require_token() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/platform/me")

    assert response.status_code == 401
