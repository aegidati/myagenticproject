"""Application use cases and services.

Convention for service functions
---------------------------------
Every application service that acts on behalf of a user MUST receive a
``RequestContext`` as its first argument.  The context is the sole source of
truth for the caller's identity and organizational scope.

Example skeleton
----------------
::

    from context import RequestContext

    def get_my_resource(ctx: RequestContext, resource_id: str) -> ...:
        # ctx.user_id    – identity
        # ctx.studio_id  – studio scope
        # ctx.company_id – company scope (may be None for studio-level ops)
        # ctx.scope      – RequestScope enum for branching
        raise NotImplementedError  # placeholder
"""
