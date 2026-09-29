from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RunnerEnrollRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    platform: str = Field(default="unknown", max_length=100)
    architecture: str = Field(default="x86_64", max_length=50)
    hostname: Optional[str] = Field(default=None, max_length=255)


class RunnerEnrollResponse(BaseModel):
    runner_id: UUID
    name: str
    enrollment_code: str
    expires_at: datetime


class RunnerExchangeRequest(BaseModel):
    enrollment_code: str = Field(..., min_length=6, max_length=64)


class RunnerExchangeResponse(BaseModel):
    runner_id: UUID
    name: str
    status: str
    runner_token: str
    created_at: datetime


class RunnerRegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    platform: str = Field(default="unknown", max_length=100)
    architecture: str = Field(default="x86_64", max_length=50)
    hostname: Optional[str] = Field(default=None, max_length=255)
    version: str = Field(default="0.1.0", max_length=50)


class RunnerRegisterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    runner_id: UUID
    name: str
    platform: str
    version: str
    status: str
    runner_token: str
    created_at: datetime


class RunnerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    platform: str
    architecture: str = "x86_64"
    hostname: Optional[str] = None
    version: str
    status: str
    last_seen_at: Optional[datetime] = None
    created_at: datetime
    revoked_at: Optional[datetime] = None
    recommended_runner_version: str = "0.1.0"
    minimum_supported_runner_version: str = "0.1.0"


class RunnerHeartbeatResponse(BaseModel):
    runner_id: UUID
    status: str
    last_seen_at: datetime
    recommended_runner_version: str = "0.1.0"
    minimum_supported_runner_version: str = "0.1.0"


class TaskClaimRequest(BaseModel):
    runner_id: UUID


class TaskHeartbeatRequest(BaseModel):
    runner_id: UUID
    current_state: Optional[str] = None


class TaskResultRequest(BaseModel):
    runner_id: UUID
    status: str = Field(..., description="COMPLETED, WAITING_FOR_HUMAN, FAILED, CANCELLED")
    message: Optional[str] = None
    result: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    requires_human_action: bool = False
    idempotency_key: Optional[str] = None


class TaskResumeResponse(BaseModel):
    task_id: UUID
    status: str
    message: str
