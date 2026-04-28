"""Request-scoped context models.

Defines the structured context object that flows through the application layer,
capturing who is making a request and within which organizational scope.

Lifecycle
---------
1. FastAPI dependency (see dependency.py) builds a ``RequestContext`` from the
   incoming auth claims.
2. The context is passed into application services as a plain value object.
3. Services use the scope helpers to make scope-aware decisions without
   re-inspecting JWT claims directly.
"""

from enum import Enum

from pydantic import BaseModel, Field

from auth.jwt_handler import JWTClaims, Role


class RequestScope(str, Enum):
    """Resolved scope of the incoming request.

    Derived from the highest-privilege scope present in the JWT roles.
    Ordering: PLATFORM > STUDIO > COMPANY.
    """

    PLATFORM = "PLATFORM"
    STUDIO = "STUDIO"
    COMPANY = "COMPANY"


def _resolve_scope(roles: list[Role]) -> RequestScope:
    """Derive the effective scope from the caller's roles.

    Platform scope takes precedence; Company scope is the fallback when
    only company-level roles are present.  Returns STUDIO for all remaining
    cases.
    """
    role_set = set(roles)
    if Role.SUPERADMIN in role_set:
        return RequestScope.PLATFORM
    if role_set & {Role.SUBTENANT_ADMIN, Role.SUBTENANT_MEMBER}:
        # Pure company users – no studio roles present
        studio_roles = role_set & {
            Role.TENANT_OWNER,
            Role.TENANT_ADMIN,
            Role.TENANT_MEMBER,
        }
        if not studio_roles:
            return RequestScope.COMPANY
    return RequestScope.STUDIO


class RequestContext(BaseModel):
    """Immutable context object propagated through the application layer.

    Attributes
    ----------
    user_id:
        Unique identifier of the authenticated user.
    studio_id:
        The Studio (Tenant) the request is operating under.
    company_id:
        The Company (Sub-Tenant) the request is operating under,
        when applicable.
    roles:
        Verbatim roles from the JWT claims.
    scope:
        Resolved organizational scope (PLATFORM / STUDIO / COMPANY).
    """

    user_id: str
    studio_id: str | None = None
    company_id: str | None = None
    roles: list[Role] = Field(default_factory=list)
    scope: RequestScope = RequestScope.STUDIO

    model_config = {"frozen": True}

    # ------------------------------------------------------------------
    # Scope helpers – no business logic, only structural predicates
    # ------------------------------------------------------------------

    @property
    def is_platform(self) -> bool:
        """True when the request originates from a Platform-level actor."""
        return self.scope == RequestScope.PLATFORM

    @property
    def is_studio(self) -> bool:
        """True when the request is operating in Studio scope."""
        return self.scope == RequestScope.STUDIO

    @property
    def is_company(self) -> bool:
        """True when the request is operating in Company scope."""
        return self.scope == RequestScope.COMPANY

    @classmethod
    def from_jwt_claims(cls, claims: JWTClaims) -> "RequestContext":
        """Build a RequestContext from validated JWT claims."""
        return cls(
            user_id=claims.user_id,
            studio_id=claims.studio_id,
            company_id=claims.current_company_id,
            roles=claims.roles,
            scope=_resolve_scope(claims.roles),
        )
