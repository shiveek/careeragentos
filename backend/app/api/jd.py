from uuid import UUID
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.db.dependencies import get_db
from app.models.job_description import JobDescription
from app.models.user import User
from app.schemas.jd_analyzer import (
    JDAnalyzeRequest,
    JDAnalysisResponse,
)
from app.services.ai_provider import (
    AIAuthenticationError,
    AIOutputParsingError,
    AIProvider,
    AIProviderError,
    AIRateLimitError,
    AITimeoutError,
    OpenAIProvider,
)
from app.services.jd_analyzer import InvalidJDError, JDAnalyzer

router = APIRouter(prefix="/api/v1/jd", tags=["Job Description Analyzer"])


def get_ai_provider() -> AIProvider:
    return OpenAIProvider(
        api_key=settings.openai_api_key,
        model_name=settings.openai_model,
    )


@router.post("/analyze", response_model=JDAnalysisResponse, status_code=status.HTTP_201_CREATED)
def analyze_job_description(
    payload: JDAnalyzeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    ai_provider: Annotated[AIProvider, Depends(get_ai_provider)],
):
    """Analyze an unstructured job description text and store the structured analysis."""
    analyzer = JDAnalyzer(ai_provider=ai_provider)

    try:
        analysis_result = analyzer.analyze(payload.description)
    except InvalidJDError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except AIAuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI service authentication failed. Please check backend server configuration.",
        )
    except (AITimeoutError, AIRateLimitError) as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is currently unavailable or rate limited. Please try again later.",
        )
    except (AIOutputParsingError, AIProviderError) as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI service failed to process job description: {str(e)}",
        )

    # Save to database
    db_jd = JobDescription(
        user_id=current_user.id,
        raw_description=payload.description.strip(),
        role_title=analysis_result.role_title,
        company_name=analysis_result.company_name,
        location=analysis_result.location,
        employment_type=analysis_result.employment_type,
        experience_level=analysis_result.experience_level,
        education_requirements=analysis_result.education_requirements,
        required_skills=analysis_result.required_skills,
        preferred_skills=analysis_result.preferred_skills,
        responsibilities=analysis_result.responsibilities,
        qualifications=analysis_result.qualifications,
        keywords=analysis_result.keywords,
        remote_policy=analysis_result.remote_policy,
        visa_or_work_authorization=analysis_result.visa_or_work_authorization,
        compensation=analysis_result.compensation_details,
        other_requirements=analysis_result.other_requirements,
        confidence_notes=analysis_result.confidence_notes,
        analysis_status="completed",
        analyzer_version=settings.jd_analyzer_version,
        model_name=settings.openai_model,
    )

    db.add(db_jd)
    db.commit()
    db.refresh(db_jd)

    # Map db_jd compensation back to response schema expected compensation_details field
    response = JDAnalysisResponse.model_validate(db_jd)
    response.compensation_details = db_jd.compensation or []
    return response


@router.get("", response_model=list[JDAnalysisResponse])
def get_user_job_descriptions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Get all analyzed job descriptions belonging to the authenticated user."""
    stmt = (
        select(JobDescription)
        .where(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.created_at.desc())
    )
    jds = db.scalars(stmt).all()

    responses = []
    for jd in jds:
        res = JDAnalysisResponse.model_validate(jd)
        res.compensation_details = jd.compensation or []
        responses.append(res)
    return responses


@router.get("/{analysis_id}", response_model=JDAnalysisResponse)
def get_job_description(
    analysis_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Get a single analyzed job description by ID if owned by authenticated user."""
    stmt = select(JobDescription).where(
        JobDescription.id == analysis_id,
        JobDescription.user_id == current_user.id,
    )
    jd = db.scalar(stmt)

    if not jd:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job description analysis not found.",
        )

    res = JDAnalysisResponse.model_validate(jd)
    res.compensation_details = jd.compensation or []
    return res


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_description(
    analysis_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Delete a job description analysis by ID if owned by authenticated user."""
    stmt = select(JobDescription).where(
        JobDescription.id == analysis_id,
        JobDescription.user_id == current_user.id,
    )
    jd = db.scalar(stmt)

    if not jd:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job description analysis not found.",
        )

    db.delete(jd)
    db.commit()
    return None
