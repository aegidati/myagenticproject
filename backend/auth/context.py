"""Request auth-context skeleton for user/studio/company scope."""

from fastapi import Header, HTTPException, status

from auth.jwt_handler import JWTClaims, Role


def get_request_context(
    x_user_id: str | None = Header(default=None, alias="X-User-ID"),
    x_studio_id: str | None = Header(default=None, alias="X-Studio-ID"),
    x_company_id: str | None = Header(default=None, alias="X-Company-ID"),
    x_roles: str | None = Header(default=None, alias="X-Roles"),
) -> JWTClaims:
    """Build a request context from headers for bootstrap/testing workflows.

    This placeholder allows endpoint wiring before real auth middleware is added.
    """
    if not x_user_id or not x_studio_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing required auth context headers",
        )

    parsed_roles: list[Role] = []
    if x_roles:
        for role_name in [part.strip() for part in x_roles.split(",") if part.strip()]:
            try:
                parsed_roles.append(Role(role_name))
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid role in X-Roles header: {role_name}",
                ) from exc

    return JWTClaims(
        user_id=x_user_id,
        studio_id=x_studio_id,
        current_company_id=x_company_id,
        roles=parsed_roles,
    )
