"""JWT and authentication skeleton utilities.

This module defines the token shape and minimal helpers that can be
extended in future issues with concrete security policies.
"""

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

from jose import JWTError, jwt
from pydantic import BaseModel, Field

from settings import settings


class Role(str, Enum):
	"""RBAC roles aligned with README and ADRs."""

	SUPERADMIN = "SUPERADMIN"
	TENANT_OWNER = "TENANT_OWNER"
	TENANT_ADMIN = "TENANT_ADMIN"
	TENANT_MEMBER = "TENANT_MEMBER"
	SUBTENANT_ADMIN = "SUBTENANT_ADMIN"
	SUBTENANT_MEMBER = "SUBTENANT_MEMBER"


class JWTClaims(BaseModel):
	"""Tenant-aware claim set used across backend and clients."""

	user_id: str
	studio_id: str
	current_company_id: str | None = None
	roles: list[Role] = Field(default_factory=list)
	exp: int | None = None


def build_claims_payload(claims: JWTClaims, expires_in_hours: int | None = None) -> dict[str, Any]:
	"""Build the serialized payload shape for an access token."""
	payload = claims.model_dump(mode="json")
	expiry_hours = expires_in_hours or settings.auth.jwt_expiration_hours
	expire_at = datetime.now(timezone.utc) + timedelta(hours=expiry_hours)
	payload["exp"] = int(expire_at.timestamp())
	return payload


def encode_access_token(claims: JWTClaims) -> str:
	"""Encode a JWT token using current environment configuration."""
	payload = build_claims_payload(claims)
	return jwt.encode(payload, settings.auth.jwt_secret, algorithm=settings.auth.jwt_algorithm)


def decode_access_token(token: str) -> JWTClaims | None:
	"""Decode and validate token signature and required claim shape.

	Returns None when the token is invalid or incomplete.
	"""
	try:
		payload = jwt.decode(token, settings.auth.jwt_secret, algorithms=[settings.auth.jwt_algorithm])
		return JWTClaims.model_validate(payload)
	except (JWTError, ValueError):
		return None
