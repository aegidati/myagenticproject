"""FastAPI endpoints for platform-level SUPERADMIN operations."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from auth.rbac import ensure_superadmin
from context import RequestContext, get_context
from delegation.runtime import DelegationRuntime
from domain import StudioId

router = APIRouter(prefix="/platform", tags=["platform"])


class PlatformMeResponse(BaseModel):
    user_id: str
    scope: str
    roles: list[str]


class StudioSummaryResponse(BaseModel):
    studio_id: str
    platform_id: str
    name: str
    studio_type: str
    status: str


def _runtime(request: Request) -> DelegationRuntime:
    return request.app.state.delegation_runtime


def _to_studio_summary(studio) -> StudioSummaryResponse:
    return StudioSummaryResponse(
        studio_id=str(studio.studio_id),
        platform_id=str(studio.platform_id),
        name=studio.name,
        studio_type=studio.studio_type.value,
        status=studio.status.value,
    )


def _require_platform(ctx: RequestContext) -> None:
    ensure_superadmin(ctx)


@router.get("/me", response_model=PlatformMeResponse)
def platform_me(
    ctx: RequestContext = Depends(get_context),
) -> PlatformMeResponse:
    _require_platform(ctx)
    return PlatformMeResponse(
        user_id=ctx.user_id,
        scope=ctx.scope.value,
        roles=[role.value for role in ctx.roles],
    )


@router.get("/studios", response_model=list[StudioSummaryResponse])
def list_studios(
    ctx: RequestContext = Depends(get_context),
    runtime: DelegationRuntime = Depends(_runtime),
) -> list[StudioSummaryResponse]:
    _require_platform(ctx)
    studios = runtime.studio_repo.list_all()
    return [_to_studio_summary(studio) for studio in studios]


@router.get("/studios/{studio_id}", response_model=StudioSummaryResponse)
def get_studio(
    studio_id: str,
    ctx: RequestContext = Depends(get_context),
    runtime: DelegationRuntime = Depends(_runtime),
) -> StudioSummaryResponse:
    _require_platform(ctx)
    studio = runtime.studio_repo.get_by_id(StudioId(studio_id))
    if studio is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Studio not found",
        )
    return _to_studio_summary(studio)
