from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.application import (
    ApplicationTaskCancelResponse,
    ApplicationTaskResponse,
)
from app.services.application_service import ApplicationService, TaskNotFoundError

router = APIRouter(prefix="/api/v1/application-tasks", tags=["Application Tasks"])


@router.get("", response_model=list[ApplicationTaskResponse])
def list_tasks(
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return ApplicationService.list_user_tasks(
        db=db,
        user_id=current_user.id,
        status=status_filter,
    )


@router.get("/{task_id}", response_model=ApplicationTaskResponse)
def get_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.get_task(
            db=db,
            task_id=task_id,
            user_id=current_user.id,
        )
    except TaskNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post("/{task_id}/cancel", response_model=ApplicationTaskCancelResponse)
def cancel_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        task = ApplicationService.cancel_task(
            db=db,
            task_id=task_id,
            user_id=current_user.id,
        )
        return ApplicationTaskCancelResponse(
            task_id=task.id,
            status=task.status,
            message=f"Task {task.id} successfully cancelled.",
        )
    except TaskNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post("/{task_id}/resume", response_model=ApplicationTaskResponse)
def resume_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Candidate resumes a task halted at WAITING_FOR_HUMAN after resolving checkpoint."""
    from app.services.runner_service import RunnerService, TaskResumeError
    try:
        return RunnerService.resume_task(
            db=db,
            task_id=task_id,
            user_id=current_user.id,
        )
    except TaskNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except TaskResumeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

