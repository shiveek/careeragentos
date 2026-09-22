from uuid import UUID
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.resume import ResumeDocument, ResumeSection
from app.models.user import User
from app.schemas.resume import ResumeCreate, ResumeResponse
from app.services.resume_parser import ResumeParser

router = APIRouter(prefix="/api/v1/resumes", tags=["Master Resumes"])


@router.post("", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
def create_master_resume(
    payload: ResumeCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Create and store a master resume document, automatically parsing sections."""
    resume_doc = ResumeDocument(
        user_id=current_user.id,
        title=payload.title,
        version=1,
        source_type="raw_text",
        raw_text=payload.raw_text.strip(),
    )
    db.add(resume_doc)
    db.commit()
    db.refresh(resume_doc)

    # Parse sections deterministically
    parsed_sections = ResumeParser.parse_sections(payload.raw_text)
    for sec_data in parsed_sections:
        sec = ResumeSection(
            resume_document_id=resume_doc.id,
            section_type=sec_data["section_type"],
            section_order=sec_data["section_order"],
            title=sec_data["title"],
            content=sec_data["content"],
        )
        db.add(sec)

    db.commit()
    db.refresh(resume_doc)

    return ResumeResponse.model_validate(resume_doc)


@router.get("", response_model=list[ResumeResponse])
def get_user_resumes(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """List all master resumes belonging to the authenticated user."""
    stmt = (
        select(ResumeDocument)
        .where(ResumeDocument.user_id == current_user.id)
        .order_by(ResumeDocument.created_at.desc())
    )
    resumes = db.scalars(stmt).all()
    return [ResumeResponse.model_validate(r) for r in resumes]


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_master_resume(
    resume_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retrieve a single master resume by ID if owned by authenticated user."""
    stmt = select(ResumeDocument).where(
        ResumeDocument.id == resume_id,
        ResumeDocument.user_id == current_user.id,
    )
    resume = db.scalar(stmt)

    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Master resume not found.",
        )

    return ResumeResponse.model_validate(resume)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_master_resume(
    resume_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Delete a master resume by ID if owned by authenticated user."""
    stmt = select(ResumeDocument).where(
        ResumeDocument.id == resume_id,
        ResumeDocument.user_id == current_user.id,
    )
    resume = db.scalar(stmt)

    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Master resume not found.",
        )

    db.delete(resume)
    db.commit()
    return None
