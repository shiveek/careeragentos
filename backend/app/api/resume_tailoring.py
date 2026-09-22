from uuid import UUID
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.api.jd import get_ai_provider
from app.db.dependencies import get_db
from app.models.candidate import CandidateProfile
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.resume import ResumeDocument, ResumeTailoringVersion
from app.models.user import User
from app.schemas.match import MatchResult
from app.schemas.resume import ResumeTailoringRequest, ResumeTailoringResponse
from app.services.ai_provider import (
    AIAuthenticationError,
    AIOutputParsingError,
    AIProvider,
    AIProviderError,
    AIRateLimitError,
    AITimeoutError,
)
from app.services.claim_validator import ClaimValidator
from app.services.resume_agent import ResumeAgent


router = APIRouter(prefix="/api/v1/resume-tailoring", tags=["Resume Tailoring Agent"])


@router.post("", response_model=ResumeTailoringResponse, status_code=status.HTTP_201_CREATED)
def create_resume_tailoring(
    payload: ResumeTailoringRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    ai_provider: Annotated[AIProvider, Depends(get_ai_provider)],
):
    """Tailor a master resume for a specific Job Description and Job Match while enforcing claim validation."""
    # 1. Validate master resume ownership
    stmt_resume = select(ResumeDocument).where(
        ResumeDocument.id == payload.master_resume_id,
        ResumeDocument.user_id == current_user.id,
    )
    master_resume = db.scalar(stmt_resume)
    if not master_resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Master resume not found.",
        )

    # 2. Validate JD ownership
    stmt_jd = select(JobDescription).where(
        JobDescription.id == payload.job_description_id,
        JobDescription.user_id == current_user.id,
    )
    jd = db.scalar(stmt_jd)
    if not jd:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job description not found.",
        )

    # 3. Validate Match ownership & alignment
    stmt_match = select(JobMatch).where(
        JobMatch.id == payload.match_id,
        JobMatch.user_id == current_user.id,
    )
    job_match = db.scalar(stmt_match)
    if not job_match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job match record not found.",
        )

    if job_match.job_description_id != jd.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job match record does not correspond to the supplied job description.",
        )

    # 4. Validate Candidate Profile
    stmt_profile = select(CandidateProfile).where(
        CandidateProfile.user_id == current_user.id,
    )
    profile = db.scalar(stmt_profile)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found.",
        )

    # Build Candidate KB dict
    cand_kb = {
        "skills": [s.skill_name for s in profile.skills or []],
        "projects": [
            {
                "id": str(p.id),
                "name": p.name,
                "description": p.description,
                "technologies": p.technologies,
            }
            for p in profile.projects or []
        ],
        "evidence": [
            {
                "id": str(e.id),
                "title": e.title,
                "description": e.description,
                "evidence_type": e.evidence_type,
                "verified": e.verified,
            }
            for e in profile.evidence or []
        ],
    }

    match_result = MatchResult(
        overall_score=job_match.overall_score,
        skills_score=job_match.skills_score,
        required_skills_score=job_match.required_skills_score,
        preferred_skills_score=job_match.preferred_skills_score,
        education_score=job_match.education_score,
        location_score=job_match.location_score,
        role_score=job_match.role_score,
        evidence_score=job_match.evidence_score,
        missing_required_skills=job_match.missing_required_skills or [],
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
    )

    # 5. Run ResumeAgent & ClaimValidator
    try:
        agent = ResumeAgent(ai_provider=ai_provider)
        raw_plan = agent.create_tailoring_plan(master_resume, jd, match_result, cand_kb)
    except AIAuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI service authentication failed. Please check server configuration.",
        )
    except (AITimeoutError, AIRateLimitError) as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is currently unavailable or rate limited.",
        )
    except (AIOutputParsingError, AIProviderError) as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI service failed to generate resume tailoring plan: {str(e)}",
        )

    validator = ClaimValidator()
    approved_plan, alignment_report = validator.validate_plan(raw_plan, master_resume, match_result, cand_kb)


    # 6. Calculate next deterministic version number for this master resume
    stmt_count = select(func.count()).select_from(ResumeTailoringVersion).where(
        ResumeTailoringVersion.master_resume_id == master_resume.id,
    )
    existing_count = db.scalar(stmt_count) or 0
    next_version = existing_count + 1

    # 7. Persist tailoring version (Master resume remains 100% immutable!)
    tailoring_ver = ResumeTailoringVersion(
        user_id=current_user.id,
        master_resume_id=master_resume.id,
        job_description_id=jd.id,
        match_id=job_match.id,
        version=next_version,
        target_role=jd.role_title or master_resume.title,
        tailoring_status="completed",
        tailored_content=approved_plan.model_dump(mode="json"),
        alignment_report=alignment_report.model_dump(mode="json"),
        warnings=approved_plan.warnings,
    )

    db.add(tailoring_ver)
    db.commit()
    db.refresh(tailoring_ver)

    return ResumeTailoringResponse.model_validate(tailoring_ver)


@router.get("", response_model=list[ResumeTailoringResponse])
def get_user_tailorings(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retrieve all tailored resume versions belonging to the authenticated user."""
    stmt = (
        select(ResumeTailoringVersion)
        .where(ResumeTailoringVersion.user_id == current_user.id)
        .order_by(ResumeTailoringVersion.created_at.desc())
    )
    tailorings = db.scalars(stmt).all()
    return [ResumeTailoringResponse.model_validate(t) for t in tailorings]


@router.get("/{tailoring_id}", response_model=ResumeTailoringResponse)
def get_tailoring_version(
    tailoring_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retrieve a single tailored resume version by ID if owned by authenticated user."""
    stmt = select(ResumeTailoringVersion).where(
        ResumeTailoringVersion.id == tailoring_id,
        ResumeTailoringVersion.user_id == current_user.id,
    )
    tailoring = db.scalar(stmt)

    if not tailoring:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume tailoring version not found.",
        )

    return ResumeTailoringResponse.model_validate(tailoring)


@router.delete("/{tailoring_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tailoring_version(
    tailoring_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Delete a tailored resume version by ID if owned by authenticated user."""
    stmt = select(ResumeTailoringVersion).where(
        ResumeTailoringVersion.id == tailoring_id,
        ResumeTailoringVersion.user_id == current_user.id,
    )
    tailoring = db.scalar(stmt)

    if not tailoring:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume tailoring version not found.",
        )

    db.delete(tailoring)
    db.commit()
    return None
