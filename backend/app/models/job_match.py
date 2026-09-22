from datetime import datetime
from uuid import UUID, uuid4
from typing import TYPE_CHECKING, Any

from sqlalchemy import Float, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB, UUID as PGUUID
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.candidate import CandidateProfile
    from app.models.job_description import JobDescription
    from app.models.user import User

JSON_TYPE = PG_JSONB().with_variant(JSON(), "sqlite")


class JobMatch(Base):
    __tablename__ = "job_matches"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    job_description_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    candidate_profile_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    overall_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    skills_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    required_skills_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    preferred_skills_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    education_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    location_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    role_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    evidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    matched_required_skills: Mapped[list[dict] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    missing_required_skills: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    matched_preferred_skills: Mapped[list[dict] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    missing_preferred_skills: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    relevant_projects: Mapped[list[dict] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    evidence_mapping: Mapped[list[dict] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    education_status: Mapped[str] = mapped_column(
        String(50),
        default="insufficient_data",
        nullable=False,
    )

    location_status: Mapped[str] = mapped_column(
        String(50),
        default="insufficient_data",
        nullable=False,
    )

    role_status: Mapped[str] = mapped_column(
        String(50),
        default="insufficient_data",
        nullable=False,
    )

    strengths: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    gaps: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    insufficient_data: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    explanation: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    match_status: Mapped[str] = mapped_column(
        String(50),
        default="completed",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        "User",
        back_populates="job_matches",
    )

    job_description: Mapped["JobDescription"] = relationship(
        "JobDescription",
    )

    candidate_profile: Mapped["CandidateProfile"] = relationship(
        "CandidateProfile",
    )
