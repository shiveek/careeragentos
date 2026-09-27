from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from typing import Optional, TYPE_CHECKING
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.application import Application
    from app.models.candidate import CandidateProfile
    from app.models.job_description import JobDescription
    from app.models.job_match import JobMatch
    from app.models.resume import ResumeDocument, ResumeTailoringVersion
    from app.models.resume_artifact import ResumeArtifact
    from app.models.runner import Runner

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    full_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    candidate_profile: Mapped[Optional["CandidateProfile"]] = relationship(
        "CandidateProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    job_descriptions: Mapped[list["JobDescription"]] = relationship(
        "JobDescription",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    job_matches: Mapped[list["JobMatch"]] = relationship(
        "JobMatch",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    resumes: Mapped[list["ResumeDocument"]] = relationship(
        "ResumeDocument",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    resume_tailorings: Mapped[list["ResumeTailoringVersion"]] = relationship(
        "ResumeTailoringVersion",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    resume_artifacts: Mapped[list["ResumeArtifact"]] = relationship(
        "ResumeArtifact",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    applications: Mapped[list["Application"]] = relationship(
        "Application",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    runners: Mapped[list["Runner"]] = relationship(
        "Runner",
        back_populates="user",
        cascade="all, delete-orphan",
    )


