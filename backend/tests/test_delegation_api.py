"""Integration tests for delegation API endpoints (Issue #11)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from auth.jwt_handler import JWTClaims, Role, encode_access_token
from main import create_app


def _headers(
    user_id: str,
    studio_id: str,
    roles: str = "TENANT_OWNER",
    company_id: str | None = None,
) -> dict[str, str]:
    role_values = [
        Role(name.strip())
        for name in roles.split(",")
        if name.strip()
    ]
    token = encode_access_token(
        JWTClaims(
            user_id=user_id,
            studio_id=studio_id,
            current_company_id=company_id,
            roles=role_values,
        )
    )
    return {
        "Authorization": f"Bearer {token}",
    }


def _create_request(
    client: TestClient,
    target_studio_id: str = "s-provider",
) -> str:
    payload = {
        "company_id": "c-1",
        "source_studio_id": "s-self",
        "target_studio_id": target_studio_id,
    }
    response = client.post(
        "/delegations",
        json=payload,
        headers=_headers(user_id="u-source-owner", studio_id="s-self"),
    )
    assert response.status_code == 201
    return response.json()["request_id"]


def test_create_delegation_returns_pending() -> None:
    app = create_app()
    client = TestClient(app)

    payload = {
        "company_id": "c-1",
        "source_studio_id": "s-self",
        "target_studio_id": "s-provider",
    }
    response = client.post(
        "/delegations",
        json=payload,
        headers=_headers(user_id="u-source-owner", studio_id="s-self"),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["company_id"] == "c-1"
    assert body["source_studio_id"] == "s-self"
    assert body["target_studio_id"] == "s-provider"


def test_accept_delegation_returns_accepted() -> None:
    app = create_app()
    client = TestClient(app)

    request_id = _create_request(client)

    response = client.post(
        f"/delegations/{request_id}/accept",
        headers=_headers(user_id="u-target-owner", studio_id="s-provider"),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ACCEPTED"
    assert body["decided_by"] == "u-target-owner"


def test_reject_delegation_returns_rejected() -> None:
    app = create_app()
    client = TestClient(app)

    request_id = _create_request(client)

    response = client.post(
        f"/delegations/{request_id}/reject",
        json={"reason": "manual rejection"},
        headers=_headers(user_id="u-target-owner", studio_id="s-provider"),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "REJECTED"
    assert body["rejection_reason"] == "manual rejection"


def test_accept_missing_request_maps_to_404() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/delegations/missing/accept",
        headers=_headers(user_id="u-target-owner", studio_id="s-provider"),
    )

    assert response.status_code == 404
    body = response.json()
    assert body["detail"]["error"] == "not_found"


def test_accept_already_processed_maps_to_409() -> None:
    app = create_app()
    client = TestClient(app)

    request_id = _create_request(client)
    reject_response = client.post(
        f"/delegations/{request_id}/reject",
        json={"reason": "already decided"},
        headers=_headers(user_id="u-target-owner", studio_id="s-provider"),
    )
    assert reject_response.status_code == 200

    response = client.post(
        f"/delegations/{request_id}/accept",
        headers=_headers(user_id="u-target-owner", studio_id="s-provider"),
    )

    assert response.status_code == 409
    body = response.json()
    assert body["detail"]["error"] == "conflict"


def test_create_invalid_target_studio_maps_to_422() -> None:
    app = create_app()
    client = TestClient(app)

    payload = {
        "company_id": "c-1",
        "source_studio_id": "s-self",
        "target_studio_id": "s-not-provider",
    }
    response = client.post(
        "/delegations",
        json=payload,
        headers=_headers(user_id="u-source-owner", studio_id="s-self"),
    )

    assert response.status_code == 422
    body = response.json()
    assert body["detail"]["error"] == "invalid_state"


def test_create_missing_company_maps_to_404() -> None:
    app = create_app()
    client = TestClient(app)

    payload = {
        "company_id": "missing-company",
        "source_studio_id": "s-self",
        "target_studio_id": "s-provider",
    }
    response = client.post(
        "/delegations",
        json=payload,
        headers=_headers(user_id="u-source-owner", studio_id="s-self"),
    )

    assert response.status_code == 404
    body = response.json()
    assert body["detail"]["error"] == "not_found"


def test_context_mismatch_source_studio_maps_to_422() -> None:
    app = create_app()
    client = TestClient(app)

    payload = {
        "company_id": "c-1",
        "source_studio_id": "s-self",
        "target_studio_id": "s-provider",
    }
    response = client.post(
        "/delegations",
        json=payload,
        headers=_headers(
            user_id="u-other-owner",
            studio_id="s-other-provider",
        ),
    )

    assert response.status_code == 422
    body = response.json()
    assert body["detail"]["error"] == "invalid_context"


def test_superadmin_can_create_delegation_without_matching_source_context(
) -> None:
    app = create_app()
    client = TestClient(app)

    payload = {
        "company_id": "c-1",
        "source_studio_id": "s-self",
        "target_studio_id": "s-provider",
    }
    response = client.post(
        "/delegations",
        json=payload,
        headers=_headers(
            user_id="u-superadmin",
            studio_id="s-other-provider",
            roles="SUPERADMIN",
        ),
    )

    assert response.status_code == 201
