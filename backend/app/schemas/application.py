from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ApplicationCreate(BaseModel):
    job_description_id: UUID
    match_id: UUID
    tailoring_version_id: UUID
    resume_artifact_id: Optional[UUID] = None
    company_name: Optional[str] = None
    role_title: Optional[str] = None
    location: Optional[str] = None
    job_url: Optional[str] = None
    source: str = "company_careers"
    priority: str = "MEDIUM"
    notes: Optional[str] = None


class ApplicationUpdate(BaseModel):
    company_name: Optional[str] = None
    role_title: Optional[str] = None
    location: Optional[str] = None
    job_url: Optional[str] = None
    source: Optional[str] = None
    priority: Optional[str] = None
    notes: Optional[str] = None


class ApplicationTransitionRequest(BaseModel):
    new_status: str
    message: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None


class ApplicationAnswerCreate(BaseModel):
    question: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1)
    source_type: str = "user_provided"
    verified: bool = False
    requires_review: bool = False


class ApplicationAnswerUpdate(BaseModel):
    question: Optional[str] = None
    answer: Optional[str] = None
    source_type: Optional[str] = None
    verified: Optional[bool] = None
    requires_review: Optional[bool] = None


class ApplicationAnswerResponse(BaseModel):
    id: UUID
    application_id: UUID
    user_id: UUID
    question: str
    answer: str
    source_type: str
    verified: bool
    requires_review: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApplicationEventResponse(BaseModel):
    id: UUID
    application_id: UUID
    user_id: UUID
    event_type: str
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    message: Optional[str] = None
    event_metadata: Optional[dict[str, Any]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApplicationTaskResponse(BaseModel):
    id: UUID
    application_id: UUID
    user_id: UUID
    task_type: str
    status: str
    payload: dict[str, Any]
    result: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    requires_human_action: bool
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ApplicationTaskCancelResponse(BaseModel):
    task_id: UUID
    status: str
    message: str


class ApplicationSnapshotSchema(BaseModel):
    company_name: Optional[str] = None
    role_title: Optional[str] = None
    location: Optional[str] = None
    job_url: Optional[str] = None
    source: Optional[str] = None
    job_description_id: Optional[str] = None
    match_id: Optional[str] = None
    match_score: Optional[float] = None
    tailoring_version_id: Optional[str] = None
    resume_artifact_id: Optional[str] = None
    created_at: Optional[str] = None


class ApplicationResponse(BaseModel):
    id: UUID
    user_id: UUID
    job_description_id: UUID
    match_id: UUID
    tailoring_version_id: UUID
    resume_artifact_id: Optional[UUID] = None
    company_name: Optional[str] = None
    role_title: Optional[str] = None
    location: Optional[str] = None
    job_url: Optional[str] = None
    source: str
    status: str
    priority: str
    is_approved: bool = False
    approved_at: Optional[datetime] = None
    approved_by_user_id: Optional[UUID] = None
    snapshot: Optional[dict[str, Any]] = None
    applied_at: Optional[datetime] = None
    last_updated_at: datetime
    created_at: datetime
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ApplicationPreparationResponse(BaseModel):
    ready: bool
    missing_requirements: list[str]
    task_id: Optional[UUID] = None
