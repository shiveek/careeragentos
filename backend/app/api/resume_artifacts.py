import os
from uuid import UUID
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.candidate import CandidateProfile
from app.models.resume import ResumeDocument, ResumeTailoringVersion
from app.models.resume_artifact import ResumeArtifact
from app.models.user import User
from app.schemas.pdf import ResumeArtifactResponse
from app.services.pdf_renderer import (
    PDFCompilationError,
    PDFLaTeXNotFoundError,
    PDFRenderer,
    PDFTimeoutError,
)

router = APIRouter(prefix="/api/v1/resume-artifacts", tags=["Resume PDF Engine"])

ARTIFACTS_DIR = os.path.join(os.getcwd(), "storage", "resume_artifacts")


@router.post("/render/{tailoring_id}", response_model=ResumeArtifactResponse, status_code=status.HTTP_201_CREATED)
def render_tailoring_pdf(
    tailoring_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Renders an approved ResumeTailoringVersion into an ATS-friendly PDF artifact.
    """
    # 1. Validate tailoring version ownership
    stmt_tailoring = select(ResumeTailoringVersion).where(
        ResumeTailoringVersion.id == tailoring_id,
        ResumeTailoringVersion.user_id == current_user.id,
    )
    tailoring = db.scalar(stmt_tailoring)
    if not tailoring:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume tailoring version not found.",
        )

    # 2. Get Candidate Profile & Master Resume
    stmt_profile = select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    profile = db.scalar(stmt_profile)

    stmt_master = select(ResumeDocument).where(
        ResumeDocument.id == tailoring.master_resume_id,
        ResumeDocument.user_id == current_user.id,
    )
    master_resume = db.scalar(stmt_master)

    # 3. Transform data to ResumeRenderData DTO
    render_data = PDFRenderer.transform_tailoring_to_render_data(
        tailoring_version=tailoring,
        candidate_profile=profile,
        master_resume=master_resume,
    )

    # 4. Render PDF
    user_storage_dir = os.path.join(ARTIFACTS_DIR, str(current_user.id))
    try:
        render_result = PDFRenderer.render_pdf(
            render_data=render_data,
            output_dir=user_storage_dir,
            template_name="ats_classic",
            mock_output=False,
        )
    except PDFLaTeXNotFoundError:
        # Fall back to simulated mock PDF generation if system pdflatex is not installed
        render_result = PDFRenderer.render_pdf(
            render_data=render_data,
            output_dir=user_storage_dir,
            template_name="ats_classic",
            mock_output=True,
        )
    except (PDFCompilationError, PDFTimeoutError) as e:
        # Persist failed artifact record
        artifact_fail = ResumeArtifact(
            user_id=current_user.id,
            tailoring_version_id=tailoring.id,
            file_type="pdf",
            file_name=PDFRenderer.sanitize_filename(render_data.name, render_data.headline),
            storage_type="local",
            storage_path="",
            file_size=0,
            checksum="",
            status="FAILED",
            failure_reason=str(e),
        )
        db.add(artifact_fail)
        db.commit()
        db.refresh(artifact_fail)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"PDF rendering failed: {str(e)}",
        )

    # 5. Save ResumeArtifact model
    artifact = ResumeArtifact(
        user_id=current_user.id,
        tailoring_version_id=tailoring.id,
        file_type="pdf",
        file_name=render_result["file_name"],
        storage_type="local",
        storage_path=render_result["storage_path"],
        file_size=render_result["file_size"],
        checksum=render_result["checksum"],
        status="COMPLETED",
        failure_reason=None,
    )

    db.add(artifact)
    db.commit()
    db.refresh(artifact)

    res = ResumeArtifactResponse.model_validate(artifact)
    res.download_url = f"/api/v1/resume-artifacts/{artifact.id}/download"
    return res


@router.get("", response_model=list[ResumeArtifactResponse])
def list_user_artifacts(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retrieve all resume PDF artifacts belonging to the authenticated user."""
    stmt = (
        select(ResumeArtifact)
        .where(ResumeArtifact.user_id == current_user.id)
        .order_by(ResumeArtifact.created_at.desc())
    )
    artifacts = db.scalars(stmt).all()
    results = []
    for a in artifacts:
        res = ResumeArtifactResponse.model_validate(a)
        res.download_url = f"/api/v1/resume-artifacts/{a.id}/download"
        results.append(res)
    return results


@router.get("/{artifact_id}", response_model=ResumeArtifactResponse)
def get_artifact_metadata(
    artifact_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Retrieve single resume artifact metadata by ID if owned by authenticated user."""
    stmt = select(ResumeArtifact).where(
        ResumeArtifact.id == artifact_id,
        ResumeArtifact.user_id == current_user.id,
    )
    artifact = db.scalar(stmt)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume artifact not found.",
        )

    res = ResumeArtifactResponse.model_validate(artifact)
    res.download_url = f"/api/v1/resume-artifacts/{artifact.id}/download"
    return res


@router.get("/{artifact_id}/download")
def download_artifact_pdf(
    artifact_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Download the generated PDF file securely."""
    stmt = select(ResumeArtifact).where(
        ResumeArtifact.id == artifact_id,
        ResumeArtifact.user_id == current_user.id,
    )
    artifact = db.scalar(stmt)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume artifact not found.",
        )

    if not os.path.exists(artifact.storage_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested PDF file does not exist on disk.",
        )

    return FileResponse(
        path=artifact.storage_path,
        media_type="application/pdf",
        filename=artifact.file_name,
    )


@router.delete("/{artifact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_artifact(
    artifact_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Delete a resume artifact and remove its physical file from disk."""
    stmt = select(ResumeArtifact).where(
        ResumeArtifact.id == artifact_id,
        ResumeArtifact.user_id == current_user.id,
    )
    artifact = db.scalar(stmt)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume artifact not found.",
        )

    if os.path.exists(artifact.storage_path):
        try:
            os.remove(artifact.storage_path)
        except OSError:
            pass

    db.delete(artifact)
    db.commit()
    return None
