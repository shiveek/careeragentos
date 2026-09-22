from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class ResumeCreate(BaseModel):
    title: str = Field(default="Master Resume", description="Title or name of this master resume document")
    raw_text: str = Field(..., min_length=20, max_length=100000, description="Raw text of the master resume")


class ResumeSectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_document_id: UUID
    section_type: str
    section_order: int
    title: str | None = None
    content: str
    created_at: datetime
    updated_at: datetime


class ResumeClaimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_section_id: UUID
    candidate_evidence_id: UUID | None = None
    claim_text: str
    source_type: str
    verified: bool
    created_at: datetime
    updated_at: datetime


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    version: int
    source_type: str
    raw_text: str
    sections: list[ResumeSectionResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ResumeClaimOutput(BaseModel):
    original_claim: str
    tailored_claim: str
    evidence_ids: list[UUID] = Field(default_factory=list)
    verified: bool = False
    change_reason: str = ""
    accepted: bool = True
    rejection_reason: str | None = None


class ResumeTailoringPlan(BaseModel):
    target_role: str | None = None
    selected_sections: list[str] = Field(default_factory=list)
    selected_skills: list[str] = Field(default_factory=list)
    selected_projects: list[dict] = Field(default_factory=list)
    selected_experience: list[dict] = Field(default_factory=list)
    rewritten_summary: str = ""
    rewritten_bullets: list[ResumeClaimOutput] = Field(default_factory=list)
    removed_or_deprioritized_items: list[str] = Field(default_factory=list)
    keyword_alignment: list[str] = Field(default_factory=list)
    evidence_map: list[dict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ResumeAlignmentReport(BaseModel):
    jd_relevance: float = Field(..., description="0.0 to 100.0 relevance rating")
    skill_alignment: float
    project_relevance: float
    evidence_coverage: float
    keyword_alignment: list[str] = Field(default_factory=list)
    unsupported_claims_count: int = 0
    warnings: list[str] = Field(default_factory=list)


class ResumeTailoringRequest(BaseModel):
    master_resume_id: UUID
    job_description_id: UUID
    match_id: UUID


class ResumeTailoringResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    master_resume_id: UUID
    job_description_id: UUID
    match_id: UUID
    version: int
    target_role: str | None = None
    tailoring_status: str
    tailored_content: dict = Field(default_factory=dict)
    alignment_report: dict = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
