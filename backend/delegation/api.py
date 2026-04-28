"""FastAPI endpoints for Company delegation workflow."""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from auth.jwt_handler import Role
from context import RequestContext, get_context
from delegation.runtime import DelegationRuntime
from delegation.transfer import (
    CompanyArchivedError,
    CompanyNotFoundError,
    CompanyStudioMismatchError,
    DelegationAlreadyProcessedError,
    DelegationRequest,
    DelegationRequestNotFoundError,
    DelegationStatus,
    InvalidTargetStudioError,
    StudioNotFoundError,
)
from domain import CompanyId, StudioId

router = APIRouter(prefix="/delegations", tags=["delegation"])


class CreateDelegationRequestBody(BaseModel):
    company_id: str
    source_studio_id: str
    target_studio_id: str


class DecideDelegationRequestBody(BaseModel):
    reason: str | None = None


class DelegationResponse(BaseModel):
    request_id: str
    company_id: str
    source_studio_id: str
    target_studio_id: str
    requested_by: str
    status: str
    decided_by: str | None = None
    rejection_reason: str | None = None


def _runtime(request: Request) -> DelegationRuntime:
    return request.app.state.delegation_runtime


def _to_response(request: DelegationRequest) -> DelegationResponse:
    return DelegationResponse(
        request_id=request.request_id,
        company_id=str(request.company_id),
        source_studio_id=str(request.source_studio_id),
        target_studio_id=str(request.target_studio_id),
        requested_by=request.requested_by,
        status=request.status.value,
        decided_by=request.decided_by,
        rejection_reason=request.rejection_reason,
    )


def _http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"error": code, "message": message})


def _ensure_studio_admin(ctx: RequestContext) -> None:
    role_set = set(ctx.roles)
    if Role.SUPERADMIN in role_set:
        return
    if not (role_set & {Role.TENANT_OWNER, Role.TENANT_ADMIN}):
        raise _http_error(
            status_code=status.HTTP_403_FORBIDDEN,
            code="forbidden",
            message="Studio admin role required",
        )


def _map_domain_error(exc: Exception) -> HTTPException:
    if isinstance(exc, (CompanyNotFoundError, StudioNotFoundError, DelegationRequestNotFoundError)):
        return _http_error(status.HTTP_404_NOT_FOUND, "not_found", str(exc))
    if isinstance(exc, DelegationAlreadyProcessedError):
        return _http_error(status.HTTP_409_CONFLICT, "conflict", str(exc))
    if isinstance(exc, (InvalidTargetStudioError, CompanyArchivedError, CompanyStudioMismatchError)):
        return _http_error(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid_state", str(exc))
    return _http_error(status.HTTP_500_INTERNAL_SERVER_ERROR, "internal_error", "Internal Server Error")


@router.post("", response_model=DelegationResponse, status_code=status.HTTP_201_CREATED)
def create_delegation(
    body: CreateDelegationRequestBody,
    ctx: RequestContext = Depends(get_context),
    runtime: DelegationRuntime = Depends(_runtime),
) -> DelegationResponse:
    _ensure_studio_admin(ctx)
    if Role.SUPERADMIN not in set(ctx.roles) and ctx.studio_id != body.source_studio_id:
        raise _http_error(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="invalid_context",
            message="source_studio_id must match current studio context",
        )

    try:
        request = runtime.service.request_delegation(
            request_id=str(uuid4()),
            company_id=CompanyId(body.company_id),
            source_studio_id=StudioId(body.source_studio_id),
            target_studio_id=StudioId(body.target_studio_id),
            requested_by=ctx.user_id,
        )
        return _to_response(request)
    except Exception as exc:  # pragma: no cover - explicit mapping below
        raise _map_domain_error(exc) from exc


@router.post("/{request_id}/accept", response_model=DelegationResponse)
def accept_delegation(
    request_id: str,
    ctx: RequestContext = Depends(get_context),
    runtime: DelegationRuntime = Depends(_runtime),
) -> DelegationResponse:
    _ensure_studio_admin(ctx)

    existing = runtime.delegation_repo.get_by_id(request_id)
    if existing is not None:
        role_set = set(ctx.roles)
        if Role.SUPERADMIN not in role_set and str(existing.target_studio_id) != ctx.studio_id:
            raise _http_error(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                code="invalid_context",
                message="Only target studio can accept this delegation",
            )

    try:
        updated = runtime.service.accept_delegation(request_id=request_id, accepted_by=ctx.user_id)
        return _to_response(updated)
    except Exception as exc:  # pragma: no cover - explicit mapping below
        raise _map_domain_error(exc) from exc


@router.post("/{request_id}/reject", response_model=DelegationResponse)
def reject_delegation(
    request_id: str,
    body: DecideDelegationRequestBody,
    ctx: RequestContext = Depends(get_context),
    runtime: DelegationRuntime = Depends(_runtime),
) -> DelegationResponse:
    _ensure_studio_admin(ctx)

    existing = runtime.delegation_repo.get_by_id(request_id)
    if existing is not None:
        role_set = set(ctx.roles)
        if Role.SUPERADMIN not in role_set and str(existing.target_studio_id) != ctx.studio_id:
            raise _http_error(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                code="invalid_context",
                message="Only target studio can reject this delegation",
            )

    try:
        updated = runtime.service.reject_delegation(
            request_id=request_id,
            rejected_by=ctx.user_id,
            reason=body.reason,
        )
        return _to_response(updated)
    except Exception as exc:  # pragma: no cover - explicit mapping below
        raise _map_domain_error(exc) from exc
