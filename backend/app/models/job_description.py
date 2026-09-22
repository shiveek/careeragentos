from datetime import datetime
from uuid import UUID, uuid4
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User

JSON_TYPE = PG_JSONB().with_variant(JSON(), "sqlite")


class JobDescription(Base):
    __tablename__ = "job_descriptions"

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

    raw_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    role_title: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    company_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    employment_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    experience_level: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    education_requirements: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    required_skills: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    preferred_skills: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    responsibilities: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    qualifications: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    keywords: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    visa_or_work_authorization: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    compensation: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    other_requirements: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    confidence_notes: Mapped[list[str] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    remote_policy: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    analysis_status: Mapped[str] = mapped_column(
        String(50),
        default="completed",
        nullable=False,
    )

    analyzer_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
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
        back_populates="job_descriptions",
    )
