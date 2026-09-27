from uuid import UUID
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_runner
from app.db.dependencies import get_db
from app.models.runner import Runner
from app.schemas.application import ApplicationTaskResponse
from app.schemas.runner import TaskClaimRequest, TaskHeartbeatRequest, TaskResultRequest
from app.services.application_service import TaskNotFoundError
from app.services.runner_service import RunnerService

router = APIRouter(prefix="/api/v1/runner/tasks", tags=["Runner Task Execution"])


@router.post("/claim", response_model=Optional[ApplicationTaskResponse])
def claim_task(
    req: TaskClaimRequest,
    runner: Annotated[Runner, Depends(get_current_runner)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Claim the next available QUEUED task for the authenticated runner's owner.
    Transactional & concurrency safe.
    """
    if runner.id != req.runner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Runner token does not match requested runner_id.",
        )
    task = RunnerService.claim_task(db=db, runner=runner)
    if not task:
        return None
    return task


@router.post("/{task_id}/heartbeat", response_model=ApplicationTaskResponse)
def task_heartbeat(
    task_id: UUID,
    req: TaskHeartbeatRequest,
    runner: Annotated[Runner, Depends(get_current_runner)],
    db: Annotated[Session, Depends(get_db)],
):
    """Extend task execution lease and report active state."""
    if runner.id != req.runner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Runner token does not match requested runner_id.",
        )
    try:
        return RunnerService.heartbeat_task(db=db, task_id=task_id, runner=runner)
    except TaskNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/{task_id}/result", response_model=ApplicationTaskResponse)
def submit_task_result(
    task_id: UUID,
    req: TaskResultRequest,
    runner: Annotated[Runner, Depends(get_current_runner)],
    db: Annotated[Session, Depends(get_db)],
):
    """Submit execution result for a claimed task and advance application state machine."""
    if runner.id != req.runner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Runner token does not match requested runner_id.",
        )
    try:
        return RunnerService.submit_task_result(
            db=db,
            task_id=task_id,
            runner=runner,
            status_val=req.status,
            result=req.result,
            error_message=req.error_message,
            requires_human_action=req.requires_human_action,
            message=req.message,
        )
    except TaskNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
