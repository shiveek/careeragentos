from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class JDAnalysisResult(BaseModel):
    role_title: str | None = Field(
        default=None,
        description="The target job role/title explicitly stated in the job description."
    )
    company_name: str | None = Field(
        default=None,
        description="The hiring company or organization name if specified."
    )
    location: str | None = Field(
        default=None,
        description="Geographic location or office region mentioned."
    )
    employment_type: str | None = Field(
        default=None,
        description="e.g. Full-time, Part-time, Internship, Contract, Temporary."
    )
    experience_level: str | None = Field(
        default=None,
        description="e.g. Entry-level, Mid-level, Senior, Executive, Internship."
    )
    required_skills: list[str] = Field(
        default_factory=list,
        description="Must-have technical or soft skills explicitly required by the job."
    )
    preferred_skills: list[str] = Field(
        default_factory=list,
        description="Nice-to-have or preferred skills and tech stack."
    )
    education_requirements: list[str] = Field(
        default_factory=list,
        description="Required or preferred degrees, majors, or academic background."
    )
    responsibilities: list[str] = Field(
        default_factory=list,
        description="Core duties and day-to-day job responsibilities."
    )
    qualifications: list[str] = Field(
        default_factory=list,
        description="Key qualifications, experience requirements, or certifications."
    )
    keywords: list[str] = Field(
        default_factory=list,
        description="Relevant industry keywords, domain terms, and tools."
    )
    remote_policy: str | None = Field(
        default=None,
        description="e.g. Remote, Hybrid, On-site, or specific policy mentioned."
    )
    visa_or_work_authorization: list[str] = Field(
        default_factory=list,
        description="Work authorization, sponsorship, or security clearance details."
    )
    compensation_details: list[str] = Field(
        default_factory=list,
        description="Salary range, stipend, equity, or benefits mentioned."
    )
    other_requirements: list[str] = Field(
        default_factory=list,
        description="Any other specific constraints, availability, or demands."
    )
    confidence_notes: list[str] = Field(
        default_factory=list,
        description="Notes regarding extraction ambiguities or explicit caveats."
    )


class JDAnalyzeRequest(BaseModel):
    description: str = Field(
        ...,
        min_length=10,
        max_length=50000,
        description="The full job description text to be analyzed."
    )


class JDAnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    raw_description: str
    role_title: str | None = None
    company_name: str | None = None
    location: str | None = None
    employment_type: str | None = None
    experience_level: str | None = None

    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)

    remote_policy: str | None = None
    visa_or_work_authorization: list[str] = Field(default_factory=list)
    compensation_details: list[str] = Field(default_factory=list)
    other_requirements: list[str] = Field(default_factory=list)
    confidence_notes: list[str] = Field(default_factory=list)

    analysis_status: str
    analyzer_version: str
    model_name: str
    created_at: datetime
    updated_at: datetime
