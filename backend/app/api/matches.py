from uuid import UUID
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.candidate import CandidateProfile
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.user import User
from app.schemas.match import JobMatchResponse
from app.services.match_engine import MatchEngine

router = APIRouter(prefix="/api/v1/matches", tags=["Job Match Engine"])


def _serialize_match(job_match: JobMatch) -> JobMatchResponse:
    """Helper to cleanly serialize JobMatch ORM instance to Pydantic response."""
    return JobMatchResponse(
        id=job_match.id,
        user_id=job_match.user_id,
        job_description_id=job_match.job_description_id,
        candidate_profile_id=job_match.candidate_profile_id,
        overall_score=job_match.overall_score,
        skills_score=job_match.skills_score,
        required_skills_score=job_match.required_skills_score,
        preferred_skills_score=job_match.preferred_skills_score,
        education_score=job_match.education_score,
        location_score=job_match.location_score,
        role_score=job_match.role_score,
        evidence_score=job_match.evidence_score,
        matched_required_skills=job_match.matched_required_skills or [],
        missing_required_skills=job_match.missing_required_skills or [],
        matched_preferred_skills=job_match.matched_preferred_skills or [],
        missing_preferred_skills=job_match.missing_preferred_skills or [],
        relevant_projects=job_match.relevant_projects or [],
        evidence_mapping=job_match.evidence_mapping or [],
        education_status=job_match.education_status,
        location_status=job_match.location_status,
        role_status=job_match.role_status,
        strengths=job_match.strengths or [],
        gaps=job_match.gaps or [],
        insufficient_data=job_match.insufficient_data or [],
        explanation=job_match.explanation,
        match_status=job_match.match_status,
        created_at=job_match.created_at,
        updated_at=job_match.updated_at,
    )


@router.post("/{job_description_id}", response_model=JobMatchResponse, status_code=status.HTTP_201_CREATED)
def create_job_match(
    job_description_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Generate or update a job-fit match for a job description owned by the current user."""
    # 1. Fetch Job Description
    stmt_jd = select(JobDescription).where(
        JobDescription.id == job_description_id,
        JobDescription.user_id == current_user.id,
    )
    jd = db.scalar(stmt_jd)

    if not jd:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job description not found.",
        )

    # 2. Fetch Candidate Profile
    stmt_profile = select(CandidateProfile).where(
        CandidateProfile.user_id == current_user.id,
    )
    profile = db.scalar(stmt_profile)

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found. Please create a profile before running job matching.",
        )

    # 3. Calculate Match
    engine = MatchEngine()
    match_result = engine.match_job_to_candidate(db, jd, profile)

    # 4. Check for existing match
    stmt_match = select(JobMatch).where(
        JobMatch.user_id == current_user.id,
        JobMatch.job_description_id == jd.id,
    )
    existing_match = db.scalar(stmt_match)

    matched_req_dicts = [m.model_dump(mode="json") for m in match_result.matched_required_skills]
    matched_pref_dicts = [m.model_dump(mode="json") for m in match_result.matched_preferred_skills]


    if existing_match:
        existing_match.candidate_profile_id = profile.id
        existing_match.overall_score = match_result.overall_score
        existing_match.skills_score = match_result.skills_score
        existing_match.required_skills_score = match_result.required_skills_score
        existing_match.preferred_skills_score = match_result.preferred_skills_score
        existing_match.education_score = match_result.education_score
        existing_match.location_score = match_result.location_score
        existing_match.role_score = match_result.role_score
        existing_match.evidence_score = match_result.evidence_score
        existing_match.matched_required_skills = matched_req_dicts
        existing_match.missing_required_skills = match_result.missing_required_skills
        existing_match.matched_preferred_skills = matched_pref_dicts
        existing_match.missing_preferred_skills = match_result.missing_preferred_skills
        existing_match.relevant_projects = match_result.relevant_projects
        existing_match.evidence_mapping = match_result.evidence_mapping
        existing_match.education_status = match_result.education_status
        existing_match.location_status = match_result.location_status
        existing_match.role_status = match_result.role_status
        existing_match.strengths = match_result.strengths
        existing_match.gaps = match_result.gaps
        existing_match.insufficient_data = match_result.insufficient_data
        existing_match.explanation = match_result.explanation

        db.commit()
        db.refresh(existing_match)
        return _serialize_match(existing_match)

    job_match = JobMatch(
        user_id=current_user.id,
        job_description_id=jd.id,
        candidate_profile_id=profile.id,
        overall_score=match_result.overall_score,
        skills_score=match_result.skills_score,
        required_skills_score=match_result.required_skills_score,
        preferred_skills_score=match_result.preferred_skills_score,
        education_score=match_result.education_score,
        location_score=match_result.location_score,
        role_score=match_result.role_score,
        evidence_score=match_result.evidence_score,
        matched_required_skills=matched_req_dicts,
        missing_required_skills=match_result.missing_required_skills,
        matched_preferred_skills=matched_pref_dicts,
        missing_preferred_skills=match_result.missing_preferred_skills,
        relevant_projects=match_result.relevant_projects,
        evidence_mapping=match_result.evidence_mapping,
        education_status=match_result.education_status,
        location_status=match_result.location_status,
        role_status=match_result.role_status,
        strengths=match_result.strengths,
        gaps=match_result.gaps,
        insufficient_data=match_result.insufficient_data,
        explanation=match_result.explanation,
        match_status="completed",
    )

    db.add(job_match)
    db.commit()
    db.refresh(job_match)
    return _serialize_match(job_match)


@router.post("/{job_description_id}/refresh", response_model=JobMatchResponse, status_code=status.HTTP_200_OK)
def refresh_job_match(
    job_description_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Refresh / recalculate job match analysis for a job description owned by current user."""
    stmt_jd = select(JobDescription).where(
        JobDescription.id == job_description_id,
        JobDescription.user_id == current_user.id,
    )
    jd = db.scalar(stmt_jd)

    if not jd:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job description not found.",
        )

    stmt_profile = select(CandidateProfile).where(
        CandidateProfile.user_id == current_user.id,
    )
    profile = db.scalar(stmt_profile)

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found. Please create a profile before refreshing match.",
        )

    engine = MatchEngine()
    match_result = engine.match_job_to_candidate(db, jd, profile)

    stmt_match = select(JobMatch).where(
        JobMatch.user_id == current_user.id,
        JobMatch.job_description_id == jd.id,
    )
    existing_match = db.scalar(stmt_match)

    matched_req_dicts = [m.model_dump(mode="json") for m in match_result.matched_required_skills]
    matched_pref_dicts = [m.model_dump(mode="json") for m in match_result.matched_preferred_skills]


    if existing_match:
        existing_match.candidate_profile_id = profile.id
        existing_match.overall_score = match_result.overall_score
        existing_match.skills_score = match_result.skills_score
        existing_match.required_skills_score = match_result.required_skills_score
        existing_match.preferred_skills_score = match_result.preferred_skills_score
        existing_match.education_score = match_result.education_score
        existing_match.location_score = match_result.location_score
        existing_match.role_score = match_result.role_score
        existing_match.evidence_score = match_result.evidence_score
        existing_match.matched_required_skills = matched_req_dicts
        existing_match.missing_required_skills = match_result.missing_required_skills
        existing_match.matched_preferred_skills = matched_pref_dicts
        existing_match.missing_preferred_skills = match_result.missing_preferred_skills
        existing_match.relevant_projects = match_result.relevant_projects
        existing_match.evidence_mapping = match_result.evidence_mapping
        existing_match.education_status = match_result.education_status
        existing_match.location_status = match_result.location_status
        existing_match.role_status = match_result.role_status
        existing_match.strengths = match_result.strengths
        existing_match.gaps = match_result.gaps
        existing_match.insufficient_data = match_result.insufficient_data
        existing_match.explanation = match_result.explanation

        db.commit()
        db.refresh(existing_match)
        return _serialize_match(existing_match)

    job_match = JobMatch(
        user_id=current_user.id,
        job_description_id=jd.id,
        candidate_profile_id=profile.id,
        overall_score=match_result.overall_score,
        skills_score=match_result.skills_score,
        required_skills_score=match_result.required_skills_score,
        preferred_skills_score=match_result.preferred_skills_score,
        education_score=match_result.education_score,
        location_score=match_result.location_score,
        role_score=match_result.role_score,
        evidence_score=match_result.evidence_score,
        matched_required_skills=matched_req_dicts,
        missing_required_skills=match_result.missing_required_skills,
        matched_preferred_skills=matched_pref_dicts,
        missing_preferred_skills=match_result.missing_preferred_skills,
        relevant_projects=match_result.relevant_projects,
        evidence_mapping=match_result.evidence_mapping,
        education_status=match_result.education_status,
        location_status=match_result.location_status,
        role_status=match_result.role_status,
        strengths=match_result.strengths,
        gaps=match_result.gaps,
        insufficient_data=match_result.insufficient_data,
        explanation=match_result.explanation,
        match_status="completed",
    )

    db.add(job_match)
    db.commit()
    db.refresh(job_match)
    return _serialize_match(job_match)


@router.get("", response_model=list[JobMatchResponse])
def get_user_matches(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retrieve all job matches belonging to the authenticated user."""
    stmt = (
        select(JobMatch)
        .where(JobMatch.user_id == current_user.id)
        .order_by(JobMatch.created_at.desc())
    )
    matches = db.scalars(stmt).all()
    return [_serialize_match(m) for m in matches]


@router.get("/{match_id}", response_model=JobMatchResponse)
def get_match(
    match_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retrieve a single job match by ID if owned by authenticated user."""
    stmt = select(JobMatch).where(
        JobMatch.id == match_id,
        JobMatch.user_id == current_user.id,
    )
    job_match = db.scalar(stmt)

    if not job_match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job match not found.",
        )

    return _serialize_match(job_match)


@router.delete("/{match_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_match(
    match_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Delete a job match by ID if owned by authenticated user."""
    stmt = select(JobMatch).where(
        JobMatch.id == match_id,
        JobMatch.user_id == current_user.id,
    )
    job_match = db.scalar(stmt)

    if not job_match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job match not found.",
        )

    db.delete(job_match)
    db.commit()
    return None
