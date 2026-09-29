from uuid import UUID
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_runner, get_current_user
from app.db.dependencies import get_db
from app.models.runner import Runner
from app.models.user import User
from app.schemas.runner import (
    RunnerEnrollRequest,
    RunnerEnrollResponse,
    RunnerExchangeRequest,
    RunnerExchangeResponse,
    RunnerHeartbeatResponse,
    RunnerRegisterRequest,
    RunnerRegisterResponse,
    RunnerResponse,
)
from app.services.runner_service import (
    EnrollmentCodeError,
    RunnerNotFoundError,
    RunnerService,
)

router = APIRouter(prefix="/api/v1/runners", tags=["Runner Management"])


@router.post("/enroll", response_model=RunnerEnrollResponse, status_code=status.HTTP_201_CREATED)
def enroll_runner(
    req: RunnerEnrollRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """User generates a one-time enrollment code to connect a local runner."""
    runner, code = RunnerService.enroll_runner(
        db=db,
        user_id=current_user.id,
        name=req.name,
        platform=req.platform,
        architecture=req.architecture,
        hostname=req.hostname,
    )
    return RunnerEnrollResponse(
        runner_id=runner.id,
        name=runner.name,
        enrollment_code=code,
        expires_at=runner.enrollment_expires_at,
    )


@router.post("/exchange", response_model=RunnerExchangeResponse)
def exchange_enrollment_code(
    req: RunnerExchangeRequest,
    db: Annotated[Session, Depends(get_db)],
):
    """Local runner exchanges a valid one-time enrollment code for a scoped runner token."""
    try:
        runner, token = RunnerService.exchange_enrollment_code(db=db, enrollment_code=req.enrollment_code)
        return RunnerExchangeResponse(
            runner_id=runner.id,
            name=runner.name,
            status=runner.status,
            runner_token=token,
            created_at=runner.created_at,
        )
    except EnrollmentCodeError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/register", response_model=RunnerRegisterResponse, status_code=status.HTTP_201_CREATED)
def register_runner(
    req: RunnerRegisterRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Directly register a new local runner for the authenticated user and receive a scoped token."""
    runner, plaintext_token = RunnerService.register_runner(
        db=db,
        user_id=current_user.id,
        name=req.name,
        platform=req.platform,
        architecture=req.architecture,
        hostname=req.hostname,
        version=req.version,
    )
    return RunnerRegisterResponse(
        runner_id=runner.id,
        name=runner.name,
        platform=runner.platform,
        version=runner.version,
        status=runner.status,
        runner_token=plaintext_token,
        created_at=runner.created_at,
    )


@router.get("", response_model=list[RunnerResponse])
def list_runners(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """List all registered runners for the authenticated user."""
    return RunnerService.list_user_runners(db=db, user_id=current_user.id)


@router.get("/{runner_id}", response_model=RunnerResponse)
def get_runner(
    runner_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Get single runner status owned by authenticated user."""
    try:
        return RunnerService.get_user_runner(db=db, runner_id=runner_id, user_id=current_user.id)
    except RunnerNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/{runner_id}/heartbeat", response_model=RunnerHeartbeatResponse)
def runner_heartbeat(
    runner_id: UUID,
    runner: Annotated[Runner, Depends(get_current_runner)],
    db: Annotated[Session, Depends(get_db)],
):
    """Record heartbeat from the authenticated local runner."""
    if runner.id != runner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Runner ID mismatch.",
        )
    updated_runner = RunnerService.heartbeat(db=db, runner=runner)
    return RunnerHeartbeatResponse(
        runner_id=updated_runner.id,
        status=updated_runner.status,
        last_seen_at=updated_runner.last_seen_at,
        recommended_runner_version=RunnerService.RECOMMENDED_VERSION,
        minimum_supported_runner_version=RunnerService.MINIMUM_SUPPORTED_VERSION,
    )


@router.post("/{runner_id}/revoke", response_model=RunnerResponse)
def revoke_runner(
    runner_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Revoke a local runner immediately."""
    try:
        return RunnerService.revoke_runner(db=db, runner_id=runner_id, user_id=current_user.id)
    except RunnerNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
