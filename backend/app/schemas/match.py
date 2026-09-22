from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class EvidenceReference(BaseModel):
    evidence_id: UUID | None = None
    evidence_type: str = Field(..., description="e.g. project, evidence_record")
    title: str
    verified: bool = False


class SkillMatch(BaseModel):
    job_skill: str
    candidate_skill: str | None = None
    matched: bool
    confidence: float = 0.0
    evidence_status: str = Field(
        ...,
        description="e.g. 'evidenced', 'not_evidenced', 'missing'"
    )
    evidence: list[EvidenceReference] = Field(default_factory=list)


class MatchResult(BaseModel):
    overall_score: float = Field(..., description="Explainable Job Fit Score between 0 and 100")
    skills_score: float = Field(..., description="Combined skill score")
    required_skills_score: float
    preferred_skills_score: float
    education_score: float
    location_score: float
    role_score: float
    evidence_score: float

    matched_required_skills: list[SkillMatch] = Field(default_factory=list)
    missing_required_skills: list[str] = Field(default_factory=list)

    matched_preferred_skills: list[SkillMatch] = Field(default_factory=list)
    missing_preferred_skills: list[str] = Field(default_factory=list)

    relevant_projects: list[dict] = Field(default_factory=list)
    evidence_mapping: list[dict] = Field(default_factory=list)

    education_status: str = Field(default="insufficient_data", description="'aligned', 'not_aligned', or 'insufficient_data'")
    location_status: str = Field(default="insufficient_data", description="'aligned', 'not_aligned', or 'insufficient_data'")
    role_status: str = Field(default="insufficient_data", description="'aligned', 'not_aligned', or 'insufficient_data'")

    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    insufficient_data: list[str] = Field(default_factory=list)
    explanation: str = Field(..., description="Human-readable explainable rationale for the score")


class JobMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    job_description_id: UUID
    candidate_profile_id: UUID

    overall_score: float
    skills_score: float
    required_skills_score: float
    preferred_skills_score: float
    education_score: float
    location_score: float
    role_score: float
    evidence_score: float

    matched_required_skills: list[dict] = Field(default_factory=list)
    missing_required_skills: list[str] = Field(default_factory=list)
    matched_preferred_skills: list[dict] = Field(default_factory=list)
    missing_preferred_skills: list[str] = Field(default_factory=list)

    relevant_projects: list[dict] = Field(default_factory=list)
    evidence_mapping: list[dict] = Field(default_factory=list)

    education_status: str
    location_status: str
    role_status: str

    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    insufficient_data: list[str] = Field(default_factory=list)
    explanation: str

    match_status: str
    created_at: datetime
    updated_at: datetime
