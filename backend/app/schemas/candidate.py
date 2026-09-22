from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, HttpUrl, Field


# --- Profile Schemas ---

class CandidateProfileCreate(BaseModel):
    headline: str | None = None
    summary: str | None = None
    location: str | None = None
    graduation_year: int | None = None
    preferred_roles: str | None = None


class CandidateProfileUpdate(BaseModel):
    headline: str | None = None
    summary: str | None = None
    location: str | None = None
    graduation_year: int | None = None
    preferred_roles: str | None = None


class CandidateProfileResponse(BaseModel):
    id: UUID
    user_id: UUID
    headline: str | None = None
    summary: str | None = None
    location: str | None = None
    graduation_year: int | None = None
    preferred_roles: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Skill Schemas ---

class CandidateSkillCreate(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=255)
    proficiency: str | None = Field(default=None, max_length=100)


class CandidateSkillUpdate(BaseModel):
    skill_name: str | None = Field(default=None, min_length=1, max_length=255)
    proficiency: str | None = Field(default=None, max_length=100)


class CandidateSkillResponse(BaseModel):
    id: UUID
    candidate_profile_id: UUID
    skill_name: str
    proficiency: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Project Schemas ---

class CandidateProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    technologies: str | None = None
    github_url: str | None = Field(default=None, max_length=500)
    project_url: str | None = Field(default=None, max_length=500)


class CandidateProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    technologies: str | None = None
    github_url: str | None = Field(default=None, max_length=500)
    project_url: str | None = Field(default=None, max_length=500)


class CandidateProjectResponse(BaseModel):
    id: UUID
    candidate_profile_id: UUID
    name: str
    description: str | None = None
    technologies: str | None = None
    github_url: str | None = None
    project_url: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Evidence Schemas ---

class CandidateEvidenceCreate(BaseModel):
    evidence_type: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=255)
    description: str
    source_reference: str | None = Field(default=None, max_length=500)
    verified: bool = False


class CandidateEvidenceUpdate(BaseModel):
    evidence_type: str | None = Field(default=None, min_length=1, max_length=100)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    source_reference: str | None = Field(default=None, max_length=500)
    verified: bool | None = None


class CandidateEvidenceResponse(BaseModel):
    id: UUID
    candidate_profile_id: UUID
    evidence_type: str
    title: str
    description: str
    source_reference: str | None = None
    verified: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Combined Knowledge Base Schema ---

class CandidateKnowledgeBaseResponse(BaseModel):
    profile: CandidateProfileResponse
    skills: list[CandidateSkillResponse] = []
    projects: list[CandidateProjectResponse] = []
    evidence: list[CandidateEvidenceResponse] = []

    model_config = ConfigDict(from_attributes=True)
