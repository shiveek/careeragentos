from datetime import datetime
from uuid import UUID
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class NormalizedJob(BaseModel):
    source_type: str = "ASHBY"
    external_id: str
    company_name: str
    title: str
    description: str
    location: str | None = "Remote"
    workplace_type: str | None = "REMOTE"  # REMOTE, HYBRID, ON_SITE
    employment_type: str | None = "FULL_TIME"
    canonical_url: str | None = None
    apply_url: str | None = None
    published_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class JobSourceCreate(BaseModel):
    name: str
    source_type: str = "ASHBY"
    base_url: str | None = None
    configuration_json: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class JobSourceUpdate(BaseModel):
    name: str | None = None
    base_url: str | None = None
    configuration_json: dict[str, Any] | None = None
    enabled: bool | None = None


class JobSourceResponse(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    source_type: str
    base_url: str | None = None
    configuration_json: dict[str, Any] | None = None
    enabled: bool
    created_at: datetime
    updated_at: datetime
    last_sync_at: datetime | None = None
    last_sync_status: str | None = None
    last_sync_error: str | None = None

    model_config = ConfigDict(from_attributes=True)


class JobListingResponse(BaseModel):
    id: UUID
    user_id: UUID
    source_id: UUID | None = None
    job_description_id: UUID | None = None
    external_id: str | None = None
    canonical_url: str | None = None
    apply_url: str | None = None
    company_name: str
    title: str
    location: str | None = None
    workplace_type: str | None = None
    employment_type: str | None = None
    description: str
    raw_text_hash: str
    status: str
    published_at: datetime | None = None
    discovered_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JobDiscoveryRunResponse(BaseModel):
    id: UUID
    user_id: UUID
    source_id: UUID | None = None
    started_at: datetime
    completed_at: datetime | None = None
    status: str
    jobs_seen: int
    jobs_created: int
    jobs_updated: int
    jobs_deduplicated: int
    jobs_failed: int
    error_summary: str | None = None

    model_config = ConfigDict(from_attributes=True)


class JobSearchProfileCreate(BaseModel):
    target_roles: list[str] = Field(default_factory=list)
    target_locations: list[str] = Field(default_factory=list)
    remote_preference: str = "ANY"
    employment_types: list[str] = Field(default_factory=list)
    minimum_match_score: float = 70.0
    excluded_companies: list[str] = Field(default_factory=list)
    excluded_keywords: list[str] = Field(default_factory=list)
    required_keywords: list[str] = Field(default_factory=list)
    preferred_keywords: list[str] = Field(default_factory=list)
    enabled: bool = True


class JobSearchProfileResponse(BaseModel):
    id: UUID
    user_id: UUID
    target_roles: list[str]
    target_locations: list[str]
    remote_preference: str
    employment_types: list[str]
    minimum_match_score: float
    excluded_companies: list[str]
    excluded_keywords: list[str]
    required_keywords: list[str]
    preferred_keywords: list[str]
    enabled: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JobApplicationPolicyCreate(BaseModel):
    minimum_match_score: float = 75.0
    auto_prepare_enabled: bool = True
    auto_queue_enabled: bool = False
    require_human_review: bool = True
    allowed_sources: list[str] = Field(default_factory=list)
    allowed_employment_types: list[str] = Field(default_factory=list)
    blocked_companies: list[str] = Field(default_factory=list)
    blocked_keywords: list[str] = Field(default_factory=list)


class JobApplicationPolicyResponse(BaseModel):
    id: UUID
    user_id: UUID
    minimum_match_score: float
    auto_prepare_enabled: bool
    auto_queue_enabled: bool
    require_human_review: bool
    allowed_sources: list[str]
    allowed_employment_types: list[str]
    blocked_companies: list[str]
    blocked_keywords: list[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JobScheduleCreate(BaseModel):
    source_id: UUID | None = None
    schedule_type: str = "HOURLY"
    interval_hours: int = 6
    cron_expression: str | None = None
    enabled: bool = True


class JobScheduleResponse(BaseModel):
    id: UUID
    user_id: UUID
    source_id: UUID | None = None
    schedule_type: str
    interval_hours: int
    cron_expression: str | None = None
    enabled: bool
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JobRecommendationResponse(BaseModel):
    listing: JobListingResponse
    match_score: float
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    evidence_supported_skills: list[str] = Field(default_factory=list)
    rank_score: float
    rank_explanation: list[str] = Field(default_factory=list)
    eligible: bool
    eligibility_reasons: list[str] = Field(default_factory=list)
    human_review_required: bool = True

    model_config = ConfigDict(from_attributes=True)
