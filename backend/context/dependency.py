"""FastAPI dependency that builds and injects a RequestContext.

This module is the single integration point between the auth skeleton (Issue #4)
and the application layer.  It consumes the header-based placeholder from
``auth.context`` and converts the raw JWT claims into a typed ``RequestContext``
that services can consume directly.

Usage in endpoints
------------------
::

    from fastapi import Depends
    from context import get_context, RequestContext

    @router.get("/some-resource")
    def handler(ctx: RequestContext = Depends(get_context)):
        if ctx.is_platform:
            ...
"""

from fastapi import Depends

from auth.context import get_request_context
from auth.jwt_handler import JWTClaims
from context.models import RequestContext


def get_context(claims: JWTClaims = Depends(get_request_context)) -> RequestContext:
    """FastAPI dependency: resolve JWT claims into a typed RequestContext.

    Inject via ``Depends(get_context)`` in any endpoint or sub-dependency.
    """
    return RequestContext.from_jwt_claims(claims)
