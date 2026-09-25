from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class ResumeRenderData(BaseModel):
    name: str = Field(default="Candidate Name")
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None
    headline: str | None = None
    summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    experience: list[dict] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)
    education: list[dict] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class ResumeArtifactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    tailoring_version_id: UUID
    file_name: str
    file_type: str
    file_size: int
    checksum: str
    status: str
    failure_reason: str | None = None
    download_url: str = ""
    created_at: datetime
    updated_at: datetime
