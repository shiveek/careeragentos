from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RunnerRegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    platform: str = Field(default="unknown", max_length=100)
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
    version: str
    status: str
    last_seen_at: Optional[datetime] = None
    created_at: datetime
    revoked_at: Optional[datetime] = None


class RunnerHeartbeatResponse(BaseModel):
    runner_id: UUID
    status: str
    last_seen_at: datetime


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
