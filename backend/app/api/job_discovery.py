from uuid import UUID
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.user import User
from app.models.job_discovery import (
    JobSource,
    JobListing,
    JobDiscoveryRun,
    JobSearchProfile,
    JobApplicationPolicy,
    JobSchedule,
)
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.schemas.job_discovery import (
    JobSourceCreate,
    JobSourceUpdate,
    JobSourceResponse,
    JobListingResponse,
    JobDiscoveryRunResponse,
    JobSearchProfileCreate,
    JobSearchProfileResponse,
    JobApplicationPolicyCreate,
    JobApplicationPolicyResponse,
    JobScheduleCreate,
    JobScheduleResponse,
    JobRecommendationResponse,
)
from app.services.job_discovery_service import JobDiscoveryService
from app.services.job_ranking import JobRankingService
from app.services.job_eligibility import JobEligibilityService
from app.services.job_scheduler import JobDiscoveryScheduler

router = APIRouter(prefix="/api/v1", tags=["Job Discovery & Scheduling Engine"])


# --- JOB SOURCES ---

@router.post("/job-sources", response_model=JobSourceResponse, status_code=status.HTTP_201_CREATED)
def create_job_source(
    payload: JobSourceCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    source = JobSource(
        user_id=current_user.id,
        name=payload.name,
        source_type=payload.source_type,
        base_url=payload.base_url,
        configuration_json=payload.configuration_json,
        enabled=payload.enabled,
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.get("/job-sources", response_model=list[JobSourceResponse])
def list_job_sources(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    stmt = select(JobSource).where(JobSource.user_id == current_user.id).order_by(JobSource.created_at.desc())
    return db.scalars(stmt).all()


@router.get("/job-sources/{source_id}", response_model=JobSourceResponse)
def get_job_source(
    source_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    source = db.scalar(select(JobSource).where(JobSource.id == source_id, JobSource.user_id == current_user.id))
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job source not found.")
    return source


@router.patch("/job-sources/{source_id}", response_model=JobSourceResponse)
def update_job_source(
    source_id: UUID,
    payload: JobSourceUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    source = db.scalar(select(JobSource).where(JobSource.id == source_id, JobSource.user_id == current_user.id))
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job source not found.")

    if payload.name is not None:
        source.name = payload.name
    if payload.base_url is not None:
        source.base_url = payload.base_url
    if payload.configuration_json is not None:
        source.configuration_json = payload.configuration_json
    if payload.enabled is not None:
        source.enabled = payload.enabled

    db.commit()
    db.refresh(source)
    return source


@router.delete("/job-sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_source(
    source_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    source = db.scalar(select(JobSource).where(JobSource.id == source_id, JobSource.user_id == current_user.id))
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job source not found.")

    db.delete(source)
    db.commit()
    return None


@router.post("/job-sources/{source_id}/sync", response_model=JobDiscoveryRunResponse)
async def sync_job_source(
    source_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    source = db.scalar(select(JobSource).where(JobSource.id == source_id, JobSource.user_id == current_user.id))
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job source not found.")

    return await JobDiscoveryService.run_discovery_for_source(db, current_user.id, source)


# --- JOB LISTINGS & DISCOVERY RUNS ---

@router.get("/job-listings", response_model=list[JobListingResponse])
def list_job_listings(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    stmt = select(JobListing).where(JobListing.user_id == current_user.id).order_by(JobListing.discovered_at.desc())
    return db.scalars(stmt).all()


@router.get("/job-listings/{listing_id}", response_model=JobListingResponse)
def get_job_listing(
    listing_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    listing = db.scalar(select(JobListing).where(JobListing.id == listing_id, JobListing.user_id == current_user.id))
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job listing not found.")
    return listing


@router.get("/job-discovery-runs", response_model=list[JobDiscoveryRunResponse])
def list_discovery_runs(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    stmt = select(JobDiscoveryRun).where(JobDiscoveryRun.user_id == current_user.id).order_by(JobDiscoveryRun.started_at.desc())
    return db.scalars(stmt).all()


# --- SEARCH PROFILES & POLICIES ---

@router.get("/job-search-profiles", response_model=JobSearchProfileResponse)
def get_job_search_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    profile = db.scalar(select(JobSearchProfile).where(JobSearchProfile.user_id == current_user.id))
    if not profile:
        profile = JobSearchProfile(
            user_id=current_user.id,
            target_roles=["Software Engineer", "Systems Engineer"],
            target_locations=["Remote"],
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.put("/job-search-profiles", response_model=JobSearchProfileResponse)
def update_job_search_profile(
    payload: JobSearchProfileCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    profile = db.scalar(select(JobSearchProfile).where(JobSearchProfile.user_id == current_user.id))
    if not profile:
        profile = JobSearchProfile(user_id=current_user.id)
        db.add(profile)

    profile.target_roles = payload.target_roles
    profile.target_locations = payload.target_locations
    profile.remote_preference = payload.remote_preference
    profile.employment_types = payload.employment_types
    profile.minimum_match_score = payload.minimum_match_score
    profile.excluded_companies = payload.excluded_companies
    profile.excluded_keywords = payload.excluded_keywords
    profile.required_keywords = payload.required_keywords
    profile.preferred_keywords = payload.preferred_keywords
    profile.enabled = payload.enabled

    db.commit()
    db.refresh(profile)
    return profile


@router.get("/job-application-policies", response_model=JobApplicationPolicyResponse)
def get_job_application_policy(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    policy = db.scalar(select(JobApplicationPolicy).where(JobApplicationPolicy.user_id == current_user.id))
    if not policy:
        policy = JobApplicationPolicy(user_id=current_user.id)
        db.add(policy)
        db.commit()
        db.refresh(policy)
    return policy


@router.put("/job-application-policies", response_model=JobApplicationPolicyResponse)
def update_job_application_policy(
    payload: JobApplicationPolicyCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    policy = db.scalar(select(JobApplicationPolicy).where(JobApplicationPolicy.user_id == current_user.id))
    if not policy:
        policy = JobApplicationPolicy(user_id=current_user.id)
        db.add(policy)

    policy.minimum_match_score = payload.minimum_match_score
    policy.auto_prepare_enabled = payload.auto_prepare_enabled
    policy.auto_queue_enabled = payload.auto_queue_enabled
    policy.require_human_review = payload.require_human_review
    policy.allowed_sources = payload.allowed_sources
    policy.allowed_employment_types = payload.allowed_employment_types
    policy.blocked_companies = payload.blocked_companies
    policy.blocked_keywords = payload.blocked_keywords

    db.commit()
    db.refresh(policy)
    return policy


# --- RECOMMENDATIONS & SCHEDULER ---

@router.get("/job-recommendations", response_model=list[JobRecommendationResponse])
def get_job_recommendations(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    listings = db.scalars(select(JobListing).where(JobListing.user_id == current_user.id)).all()
    profile = db.scalar(select(JobSearchProfile).where(JobSearchProfile.user_id == current_user.id))
    policy = db.scalar(select(JobApplicationPolicy).where(JobApplicationPolicy.user_id == current_user.id))

    recommendations: list[JobRecommendationResponse] = []

    for listing in listings:
        match = None
        if listing.job_description_id:
            match = db.scalar(select(JobMatch).where(JobMatch.job_description_id == listing.job_description_id, JobMatch.user_id == current_user.id))

        rank_score, rank_reasons = JobRankingService.rank_listing(listing, match, profile)
        eligible, eval_reasons, human_req = JobEligibilityService.evaluate_eligibility(listing, match, policy, profile)

        matched_skills: list[str] = []
        missing_skills: list[str] = []
        if match:
            for item in (match.matched_required_skills or []) + (match.matched_preferred_skills or []):
                if isinstance(item, dict) and item.get("job_skill"):
                    matched_skills.append(str(item["job_skill"]))
                elif isinstance(item, str):
                    matched_skills.append(item)
            missing_skills = list(match.missing_required_skills or []) + list(match.missing_preferred_skills or [])

        recommendations.append(
            JobRecommendationResponse(
                listing=JobListingResponse.model_validate(listing),
                match_score=match.overall_score if match else 0.0,
                matched_skills=matched_skills,
                missing_skills=missing_skills,
                evidence_supported_skills=[
                    str(e["skill"]) for e in (match.evidence_mapping or [])
                    if isinstance(e, dict) and e.get("evidence_status") == "evidenced" and e.get("skill")
                ] if match else [],
                rank_score=rank_score,
                rank_explanation=rank_reasons,
                eligible=eligible,
                eligibility_reasons=eval_reasons,
                human_review_required=human_req,
            )
        )

    recommendations.sort(key=lambda x: x.rank_score, reverse=True)
    return recommendations


@router.get("/job-schedules", response_model=list[JobScheduleResponse])
def list_job_schedules(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    stmt = select(JobSchedule).where(JobSchedule.user_id == current_user.id)
    return db.scalars(stmt).all()


@router.post("/job-schedules", response_model=JobScheduleResponse, status_code=status.HTTP_201_CREATED)
def create_job_schedule(
    payload: JobScheduleCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    if payload.source_id is not None:
        source = db.scalar(
            select(JobSource).where(
                JobSource.id == payload.source_id,
                JobSource.user_id == current_user.id,
            )
        )
        if not source:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job source not found.",
            )

    sched = JobSchedule(
        user_id=current_user.id,
        source_id=payload.source_id,
        schedule_type=payload.schedule_type,
        interval_hours=payload.interval_hours,
        cron_expression=payload.cron_expression,
        enabled=payload.enabled,
    )
    db.add(sched)
    db.commit()
    db.refresh(sched)
    return sched


@router.post("/job-schedules/process-due", status_code=status.HTTP_200_OK)
async def process_due_schedules(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    count = await JobDiscoveryScheduler.process_due_schedules(db, current_user.id)
    return {"status": "success", "processed_schedules": count}
