"""Request auth-context dependency using Authorization Bearer tokens."""

from fastapi import Header, HTTPException, status

from auth.jwt_handler import JWTClaims, decode_access_token


def get_request_context(
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> JWTClaims:
    """Build a request context from a Bearer JWT token."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header",
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header format",
        )

    claims = decode_access_token(token)
    if claims is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )

    return claims
