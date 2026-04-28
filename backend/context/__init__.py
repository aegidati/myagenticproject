"""Request context package.

Public API
----------
- ``RequestContext``  – immutable context value object
- ``RequestScope``    – resolved scope enum (PLATFORM / STUDIO / COMPANY)
- ``get_context``     – FastAPI dependency that builds the context
"""

from context.dependency import get_context
from context.models import RequestContext, RequestScope

__all__ = [
    "RequestContext",
    "RequestScope",
    "get_context",
]
