from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.candidate import (
    CandidateEvidence,
    CandidateProfile,
    CandidateProject,
    CandidateSkill,
)
from app.models.user import User
from app.schemas.candidate import (
    CandidateEvidenceCreate,
    CandidateEvidenceResponse,
    CandidateEvidenceUpdate,
    CandidateKnowledgeBaseResponse,
    CandidateProfileCreate,
    CandidateProfileResponse,
    CandidateProfileUpdate,
    CandidateProjectCreate,
    CandidateProjectResponse,
    CandidateProjectUpdate,
    CandidateSkillCreate,
    CandidateSkillResponse,
    CandidateSkillUpdate,
)

router = APIRouter(
    prefix="/api/v1/candidate-profile",
    tags=["Candidate Profile"],
)


def _get_user_profile(
    db: Session,
    user_id: UUID,
) -> CandidateProfile:
    """Helper to fetch profile for current user or raise 404."""
    profile = db.scalar(
        select(CandidateProfile).where(CandidateProfile.user_id == user_id)
    )
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found.",
        )
    return profile


# --- Profile Endpoints ---

@router.post(
    "",
    response_model=CandidateProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_profile(
    profile_data: CandidateProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing_profile = db.scalar(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    if existing_profile:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A candidate profile already exists for this user.",
        )

    profile = CandidateProfile(
        user_id=current_user.id,
        headline=profile_data.headline,
        summary=profile_data.summary,
        location=profile_data.location,
        graduation_year=profile_data.graduation_year,
        preferred_roles=profile_data.preferred_roles,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.get(
    "",
    response_model=CandidateProfileResponse,
)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_user_profile(db, current_user.id)


@router.put(
    "",
    response_model=CandidateProfileResponse,
)
def update_profile(
    profile_data: CandidateProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)

    update_data = profile_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return profile


# --- Skill Endpoints ---

@router.post(
    "/skills",
    response_model=CandidateSkillResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_skill(
    skill_data: CandidateSkillCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    skill = CandidateSkill(
        candidate_profile_id=profile.id,
        skill_name=skill_data.skill_name,
        proficiency=skill_data.proficiency,
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return skill


@router.get(
    "/skills",
    response_model=list[CandidateSkillResponse],
)
def list_skills(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    skills = db.scalars(
        select(CandidateSkill).where(CandidateSkill.candidate_profile_id == profile.id)
    ).all()
    return list(skills)


@router.put(
    "/skills/{skill_id}",
    response_model=CandidateSkillResponse,
)
def update_skill(
    skill_id: UUID,
    skill_data: CandidateSkillUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    skill = db.scalar(
        select(CandidateSkill).where(
            CandidateSkill.id == skill_id,
            CandidateSkill.candidate_profile_id == profile.id,
        )
    )
    if not skill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Skill not found or access denied.",
        )

    update_data = skill_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(skill, field, value)

    db.commit()
    db.refresh(skill)
    return skill


@router.delete(
    "/skills/{skill_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_skill(
    skill_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    skill = db.scalar(
        select(CandidateSkill).where(
            CandidateSkill.id == skill_id,
            CandidateSkill.candidate_profile_id == profile.id,
        )
    )
    if not skill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Skill not found or access denied.",
        )

    db.delete(skill)
    db.commit()
    return None


# --- Project Endpoints ---

@router.post(
    "/projects",
    response_model=CandidateProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    project_data: CandidateProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    project = CandidateProject(
        candidate_profile_id=profile.id,
        name=project_data.name,
        description=project_data.description,
        technologies=project_data.technologies,
        github_url=project_data.github_url,
        project_url=project_data.project_url,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get(
    "/projects",
    response_model=list[CandidateProjectResponse],
)
def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    projects = db.scalars(
        select(CandidateProject).where(CandidateProject.candidate_profile_id == profile.id)
    ).all()
    return list(projects)


@router.put(
    "/projects/{project_id}",
    response_model=CandidateProjectResponse,
)
def update_project(
    project_id: UUID,
    project_data: CandidateProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    project = db.scalar(
        select(CandidateProject).where(
            CandidateProject.id == project_id,
            CandidateProject.candidate_profile_id == profile.id,
        )
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied.",
        )

    update_data = project_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    return project


@router.delete(
    "/projects/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    project = db.scalar(
        select(CandidateProject).where(
            CandidateProject.id == project_id,
            CandidateProject.candidate_profile_id == profile.id,
        )
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied.",
        )

    db.delete(project)
    db.commit()
    return None


# --- Evidence Endpoints ---

@router.post(
    "/evidence",
    response_model=CandidateEvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_evidence(
    evidence_data: CandidateEvidenceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    evidence = CandidateEvidence(
        candidate_profile_id=profile.id,
        evidence_type=evidence_data.evidence_type,
        title=evidence_data.title,
        description=evidence_data.description,
        source_reference=evidence_data.source_reference,
        verified=evidence_data.verified,
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return evidence


@router.get(
    "/evidence",
    response_model=list[CandidateEvidenceResponse],
)
def list_evidence(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    evidence = db.scalars(
        select(CandidateEvidence).where(CandidateEvidence.candidate_profile_id == profile.id)
    ).all()
    return list(evidence)


@router.put(
    "/evidence/{evidence_id}",
    response_model=CandidateEvidenceResponse,
)
def update_evidence(
    evidence_id: UUID,
    evidence_data: CandidateEvidenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    evidence = db.scalar(
        select(CandidateEvidence).where(
            CandidateEvidence.id == evidence_id,
            CandidateEvidence.candidate_profile_id == profile.id,
        )
    )
    if not evidence:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence record not found or access denied.",
        )

    update_data = evidence_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(evidence, field, value)

    db.commit()
    db.refresh(evidence)
    return evidence


@router.delete(
    "/evidence/{evidence_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_evidence(
    evidence_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    evidence = db.scalar(
        select(CandidateEvidence).where(
            CandidateEvidence.id == evidence_id,
            CandidateEvidence.candidate_profile_id == profile.id,
        )
    )
    if not evidence:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence record not found or access denied.",
        )

    db.delete(evidence)
    db.commit()
    return None


# --- Combined Knowledge Base Endpoint ---

@router.get(
    "/full",
    response_model=CandidateKnowledgeBaseResponse,
)
def get_full_knowledge_base(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_user_profile(db, current_user.id)
    skills = db.scalars(
        select(CandidateSkill).where(CandidateSkill.candidate_profile_id == profile.id)
    ).all()
    projects = db.scalars(
        select(CandidateProject).where(CandidateProject.candidate_profile_id == profile.id)
    ).all()
    evidence = db.scalars(
        select(CandidateEvidence).where(CandidateEvidence.candidate_profile_id == profile.id)
    ).all()

    return {
        "profile": profile,
        "skills": list(skills),
        "projects": list(projects),
        "evidence": list(evidence),
    }
