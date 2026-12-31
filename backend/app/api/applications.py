from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.application import (
    ApplicationAnswerCreate,
    ApplicationAnswerResponse,
    ApplicationAnswerUpdate,
    ApplicationCreate,
    ApplicationEventResponse,
    ApplicationPreparationResponse,
    ApplicationResponse,
    ApplicationTaskResponse,
    ApplicationTransitionRequest,
    ApplicationUpdate,
)
from app.services.application_service import (
    AnswerNotFoundError,
    ApplicationNotFoundError,
    ApplicationService,
    DuplicateApplicationError,
    InvalidRelationshipError,
)
from app.services.application_state import ApplicationStateError

router = APIRouter(prefix="/api/v1/applications", tags=["Applications"])


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    application_in: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.create_application(
            db=db,
            user_id=current_user.id,
            application_in=application_in,
        )
    except DuplicateApplicationError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except InvalidRelationshipError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.get("", response_model=list[ApplicationResponse])
def list_applications(
    status_filter: Optional[str] = Query(None, alias="status"),
    company_name: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return ApplicationService.list_applications(
        db=db,
        user_id=current_user.id,
        status=status_filter,
        company_name=company_name,
    )


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.get_application(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.patch("/{application_id}", response_model=ApplicationResponse)
def update_application(
    application_id: UUID,
    update_in: ApplicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.update_application_metadata(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
            update_in=update_in,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post("/{application_id}/prepare", response_model=ApplicationPreparationResponse)
def prepare_application(
    application_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.prepare_application(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post("/{application_id}/approve", response_model=ApplicationResponse)
def approve_application(
    application_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.services.application_orchestrator import ApplicationOrchestrator
    try:
        return ApplicationOrchestrator.approve_application(
            db=db,
            user_id=current_user.id,
            application_id=application_id,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post("/{application_id}/transition", response_model=ApplicationResponse)
def transition_application(
    application_id: UUID,
    transition_in: ApplicationTransitionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.transition_application(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
            new_status=transition_in.new_status,
            message=transition_in.message,
            metadata=transition_in.metadata,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except ApplicationStateError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(
    application_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        ApplicationService.delete_application(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.get("/{application_id}/events", response_model=list[ApplicationEventResponse])
def list_application_events(
    application_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.list_application_events(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


# --- Application Answers ---


@router.post("/{application_id}/answers", response_model=ApplicationAnswerResponse, status_code=status.HTTP_201_CREATED)
def create_application_answer(
    application_id: UUID,
    answer_in: ApplicationAnswerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.create_answer(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
            question=answer_in.question,
            answer=answer_in.answer,
            source_type=answer_in.source_type,
            verified=answer_in.verified,
            requires_review=answer_in.requires_review,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.get("/{application_id}/answers", response_model=list[ApplicationAnswerResponse])
def list_application_answers(
    application_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.list_answers(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.patch("/{application_id}/answers/{answer_id}", response_model=ApplicationAnswerResponse)
def update_application_answer(
    application_id: UUID,
    answer_id: UUID,
    update_in: ApplicationAnswerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.update_answer(
            db=db,
            application_id=application_id,
            answer_id=answer_id,
            user_id=current_user.id,
            question=update_in.question,
            answer=update_in.answer,
            source_type=update_in.source_type,
            verified=update_in.verified,
            requires_review=update_in.requires_review,
        )
    except (ApplicationNotFoundError, AnswerNotFoundError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.delete("/{application_id}/answers/{answer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application_answer(
    application_id: UUID,
    answer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        ApplicationService.delete_answer(
            db=db,
            application_id=application_id,
            answer_id=answer_id,
            user_id=current_user.id,
        )
    except (ApplicationNotFoundError, AnswerNotFoundError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


# --- Application Tasks ---


@router.get("/{application_id}/tasks", response_model=list[ApplicationTaskResponse])
def list_application_tasks(
    application_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return ApplicationService.list_application_tasks(
            db=db,
            application_id=application_id,
            user_id=current_user.id,
        )
    except ApplicationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
