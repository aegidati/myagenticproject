"""
FastAPI application entry point.

This is a minimal bootstrap scaffold.
Domain logic resides in domain/, application/, and adapters/.
"""

import logging

from fastapi import FastAPI
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from delegation.api import router as delegation_router
from delegation.runtime import build_default_runtime
from platform_api.api import router as platform_router
from settings import settings


def configure_logging() -> None:
    """Configure process-wide logging once at startup."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    configure_logging()
    logger = logging.getLogger("backend.bootstrap")

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Multi-tenant SaaS platform: Platform / Studio / Company",
    )

    # CORS middleware placeholder
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # In-memory runtime wiring for delegation endpoints in template phase.
    app.state.delegation_runtime = build_default_runtime()
    app.include_router(delegation_router)
    app.include_router(platform_router)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        _request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """Return a safe generic payload for unhandled errors."""
        logger.exception("Unhandled application error", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal Server Error"},
        )

    @app.get("/health")
    def health_check() -> dict[str, str]:
        """Health check endpoint."""
        return {"status": "ok"}

    logger.info("Backend bootstrap initialized")
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.host, port=settings.port)
