from datetime import datetime
from uuid import UUID, uuid4
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB, UUID as PGUUID
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.candidate import CandidateEvidence
    from app.models.job_description import JobDescription
    from app.models.job_match import JobMatch
    from app.models.user import User

JSON_TYPE = PG_JSONB().with_variant(JSON(), "sqlite")


class ResumeDocument(Base):
    __tablename__ = "resume_documents"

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

    title: Mapped[str] = mapped_column(
        String(255),
        default="Master Resume",
        nullable=False,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    source_type: Mapped[str] = mapped_column(
        String(100),
        default="raw_text",
        nullable=False,
    )

    raw_text: Mapped[str] = mapped_column(
        Text,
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
        back_populates="resumes",
    )

    sections: Mapped[list["ResumeSection"]] = relationship(
        "ResumeSection",
        back_populates="resume_document",
        cascade="all, delete-orphan",
        order_by="ResumeSection.section_order",
    )


class ResumeSection(Base):
    __tablename__ = "resume_sections"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    resume_document_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("resume_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    section_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    section_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    title: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    resume_document: Mapped[ResumeDocument] = relationship(
        "ResumeDocument",
        back_populates="sections",
    )

    claims: Mapped[list["ResumeClaim"]] = relationship(
        "ResumeClaim",
        back_populates="resume_section",
        cascade="all, delete-orphan",
    )


class ResumeClaim(Base):
    __tablename__ = "resume_claims"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    resume_section_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("resume_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    candidate_evidence_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("candidate_evidence.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    claim_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    source_type: Mapped[str] = mapped_column(
        String(100),
        default="master_resume",
        nullable=False,
    )

    verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    resume_section: Mapped[ResumeSection] = relationship(
        "ResumeSection",
        back_populates="claims",
    )

    candidate_evidence: Mapped["CandidateEvidence | None"] = relationship(
        "CandidateEvidence",
    )


class ResumeTailoringVersion(Base):
    __tablename__ = "resume_tailoring_versions"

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

    master_resume_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("resume_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    job_description_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    match_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("job_matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    target_role: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    tailoring_status: Mapped[str] = mapped_column(
        String(50),
        default="completed",
        nullable=False,
    )

    tailored_content: Mapped[dict] = mapped_column(
        JSON_TYPE,
        nullable=False,
    )

    alignment_report: Mapped[dict] = mapped_column(
        JSON_TYPE,
        nullable=False,
    )

    warnings: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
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
        back_populates="resume_tailorings",
    )

    master_resume: Mapped[ResumeDocument] = relationship(
        "ResumeDocument",
    )

    job_description: Mapped["JobDescription"] = relationship(
        "JobDescription",
    )

    match: Mapped["JobMatch"] = relationship(
        "JobMatch",
    )
