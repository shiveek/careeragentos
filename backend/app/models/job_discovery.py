from datetime import datetime
from uuid import UUID, uuid4
from typing import TYPE_CHECKING, Any
from enum import Enum

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, Float, func
from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.job_description import JobDescription

JSON_TYPE = PG_JSONB().with_variant(JSON(), "sqlite")


class SourceType(str, Enum):
    ASHBY = "ASHBY"
    LEVER = "LEVER"
    GREENHOUSE = "GREENHOUSE"
    RSS = "RSS"
    GENERIC_JSON = "GENERIC_JSON"
    MANUAL = "MANUAL"


class ListingStatus(str, Enum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    EXPIRED = "EXPIRED"
    ARCHIVED = "ARCHIVED"


class JobSource(Base):
    __tablename__ = "job_sources"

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

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    source_type: Mapped[str] = mapped_column(
        String(50),
        default=SourceType.ASHBY.value,
        nullable=False,
    )

    base_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
    )

    configuration_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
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

    last_sync_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    last_sync_status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    last_sync_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    user: Mapped["User"] = relationship("User", backref="job_sources")
    listings: Mapped[list["JobListing"]] = relationship("JobListing", back_populates="source", cascade="all, delete-orphan")


class JobListing(Base):
    __tablename__ = "job_listings"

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

    source_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("job_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    job_description_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    external_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    canonical_url: Mapped[str | None] = mapped_column(
        String(1024),
        nullable=True,
        index=True,
    )

    apply_url: Mapped[str | None] = mapped_column(
        String(1024),
        nullable=True,
    )

    company_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    workplace_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    employment_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    raw_payload: Mapped[dict[str, Any] | None] = mapped_column(
        JSON_TYPE,
        nullable=True,
    )

    raw_text_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default=ListingStatus.ACTIVE.value,
        nullable=False,
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    discovered_at: Mapped[datetime] = mapped_column(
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

    source: Mapped["JobSource"] = relationship("JobSource", back_populates="listings")
    job_description: Mapped["JobDescription | None"] = relationship("JobDescription")


class JobDiscoveryRun(Base):
    __tablename__ = "job_discovery_runs"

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

    source_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("job_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="RUNNING",
        nullable=False,
    )

    jobs_seen: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    jobs_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    jobs_updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    jobs_deduplicated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    jobs_failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)


class JobSearchProfile(Base):
    __tablename__ = "job_search_profiles"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    target_roles: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    target_locations: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    remote_preference: Mapped[str] = mapped_column(String(50), default="ANY", nullable=False)
    employment_types: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    minimum_match_score: Mapped[float] = mapped_column(Float, default=70.0, nullable=False)

    excluded_companies: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    excluded_keywords: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    required_keywords: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    preferred_keywords: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)

    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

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


class JobApplicationPolicy(Base):
    __tablename__ = "job_application_policies"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    minimum_match_score: Mapped[float] = mapped_column(Float, default=75.0, nullable=False)
    auto_prepare_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    auto_queue_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    require_human_review: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    allowed_sources: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    allowed_employment_types: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    blocked_companies: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)
    blocked_keywords: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, nullable=False)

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


class JobSchedule(Base):
    __tablename__ = "job_schedules"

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

    source_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("job_sources.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    schedule_type: Mapped[str] = mapped_column(String(50), default="HOURLY", nullable=False)
    interval_hours: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    cron_expression: Mapped[str | None] = mapped_column(String(100), nullable=True)

    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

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
