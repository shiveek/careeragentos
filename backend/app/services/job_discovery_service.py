import logging
from datetime import datetime, timezone
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.job_discovery import (
    JobSource,
    JobListing,
    JobDiscoveryRun,
    JobSearchProfile,
    JobApplicationPolicy,
    ListingStatus,
)
from app.models.job_description import JobDescription
from app.models.candidate import CandidateProfile
from app.schemas.job_discovery import NormalizedJob
from app.services.job_sources.registry import ConnectorRegistry
from app.services.job_deduplication import JobDeduplicationEngine
from app.services.job_ranking import JobRankingService
from app.services.job_eligibility import JobEligibilityService
from app.services.jd_analyzer import JDAnalyzer
from app.services.ai_provider import MockAIProvider
from app.services.match_engine import MatchEngine

logger = logging.getLogger(__name__)


class JobDiscoveryService:
    @classmethod
    async def run_discovery_for_source(cls, db: Session, user_id: Any, source: JobSource) -> JobDiscoveryRun:
        run = JobDiscoveryRun(
            user_id=user_id,
            source_id=source.id,
            started_at=datetime.now(timezone.utc),
            status="RUNNING",
        )
        db.add(run)
        db.commit()
        db.refresh(run)

        try:
            connector = ConnectorRegistry.get_connector(source.source_type)
            config = source.configuration_json or {}
            normalized_jobs = await connector.discover_jobs(config=config, base_url=source.base_url)

            run.jobs_seen = len(normalized_jobs)

            for job in normalized_jobs:
                try:
                    cls.process_normalized_job(db, user_id, source, job, run)
                except Exception as ex:
                    run.jobs_failed += 1
                    logger.error(f"Error processing job {job.external_id}: {ex}")

            source.last_sync_at = datetime.now(timezone.utc)
            source.last_sync_status = "SUCCESS"
            source.last_sync_error = None
            run.status = "COMPLETED"

        except Exception as e:
            source.last_sync_at = datetime.now(timezone.utc)
            source.last_sync_status = "FAILED"
            source.last_sync_error = str(e)
            run.status = "FAILED"
            run.error_summary = str(e)

        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return run

    @classmethod
    def process_normalized_job(
        cls,
        db: Session,
        user_id: Any,
        source: JobSource | None,
        job: NormalizedJob,
        run: JobDiscoveryRun | None = None,
    ) -> JobListing:
        content_hash = JobDeduplicationEngine.compute_content_hash(
            job.company_name, job.title, job.location, job.description
        )

        existing = JobDeduplicationEngine.find_existing_listing(db, user_id, job)

        if existing:
            if run:
                run.jobs_deduplicated += 1
                run.jobs_updated += 1
            existing.title = job.title
            existing.company_name = job.company_name
            existing.location = job.location
            existing.description = job.description
            existing.apply_url = job.apply_url or existing.apply_url
            existing.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(existing)
            listing = existing
        else:
            if run:
                run.jobs_created += 1

            listing = JobListing(
                user_id=user_id,
                source_id=source.id if source else None,
                external_id=job.external_id,
                canonical_url=job.canonical_url,
                apply_url=job.apply_url,
                company_name=job.company_name,
                title=job.title,
                location=job.location,
                workplace_type=job.workplace_type,
                employment_type=job.employment_type,
                description=job.description,
                raw_payload=job.metadata,
                raw_text_hash=content_hash,
                status=ListingStatus.ACTIVE.value,
                published_at=job.published_at,
            )
            db.add(listing)
            db.commit()
            db.refresh(listing)

        # Trigger JD Analyzer if no JD linked yet
        if not listing.job_description_id:
            try:
                analyzer = JDAnalyzer(ai_provider=MockAIProvider())
                analysis_res = analyzer.analyze(description=listing.description)
                jd = JobDescription(
                    user_id=user_id,
                    raw_description=listing.description,
                    role_title=analysis_res.role_title or listing.title,
                    company_name=analysis_res.company_name or listing.company_name,
                    location=analysis_res.location or listing.location,
                    employment_type=analysis_res.employment_type or listing.employment_type,
                    experience_level=analysis_res.experience_level,
                    education_requirements=analysis_res.education_requirements,
                    required_skills=analysis_res.required_skills,
                    preferred_skills=analysis_res.preferred_skills,
                    responsibilities=analysis_res.responsibilities,
                    qualifications=analysis_res.qualifications,
                    analyzer_version="1.0.0",
                    model_name="mock-provider",
                )
                db.add(jd)
                db.commit()
                db.refresh(jd)
                listing.job_description_id = jd.id
                db.commit()
            except Exception as e:
                logger.error(f"JD Analysis failed for listing {listing.id}: {e}")

        # Trigger Match Engine if candidate profile exists
        if listing.job_description_id:
            try:
                prof = db.scalar(select(CandidateProfile).where(CandidateProfile.user_id == user_id))
                if prof:
                    engine = MatchEngine(db=db)
                    engine.compute_and_save_match(user_id=user_id, job_description_id=listing.job_description_id)
            except Exception as e:
                logger.error(f"Match calculation failed for listing {listing.id}: {e}")

        return listing
