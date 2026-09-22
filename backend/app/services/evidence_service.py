from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.candidate import CandidateEvidence, CandidateProject, CandidateSkill


def _to_uuid(val: UUID | str) -> UUID:
    if isinstance(val, UUID):
        return val
    return UUID(str(val))


def has_skill(
    db: Session,
    candidate_profile_id: UUID | str,
    skill_name: str,
) -> bool:
    """Check whether a candidate profile includes a given skill (case-insensitive)."""
    profile_uuid = _to_uuid(candidate_profile_id)
    stmt = select(CandidateSkill).where(
        CandidateSkill.candidate_profile_id == profile_uuid,
        func.lower(CandidateSkill.skill_name) == skill_name.strip().lower(),
    )
    skill = db.scalar(stmt)
    return skill is not None


def get_projects_for_skill(
    db: Session,
    candidate_profile_id: UUID | str,
    skill_name: str,
) -> list[CandidateProject]:
    """Retrieve candidate projects that demonstrate a given skill (searching name, technologies, description)."""
    profile_uuid = _to_uuid(candidate_profile_id)
    search_pattern = f"%{skill_name.strip()}%"
    stmt = select(CandidateProject).where(
        CandidateProject.candidate_profile_id == profile_uuid,
        (
            CandidateProject.name.ilike(search_pattern)
            | CandidateProject.technologies.ilike(search_pattern)
            | CandidateProject.description.ilike(search_pattern)
        ),
    )
    return list(db.scalars(stmt).all())


def get_evidence_for_skill(
    db: Session,
    candidate_profile_id: UUID | str,
    skill_name: str,
) -> list[CandidateEvidence]:
    """Retrieve candidate evidence supporting a given skill (searching title, description, source_reference)."""
    profile_uuid = _to_uuid(candidate_profile_id)
    search_pattern = f"%{skill_name.strip()}%"
    stmt = select(CandidateEvidence).where(
        CandidateEvidence.candidate_profile_id == profile_uuid,
        (
            CandidateEvidence.title.ilike(search_pattern)
            | CandidateEvidence.description.ilike(search_pattern)
            | CandidateEvidence.source_reference.ilike(search_pattern)
        ),
    )
    return list(db.scalars(stmt).all())


def is_evidence_verified(
    db: Session,
    evidence_id: UUID | str,
) -> bool:
    """Check if a specific evidence record is marked as verified."""
    ev_uuid = _to_uuid(evidence_id)
    stmt = select(CandidateEvidence.verified).where(
        CandidateEvidence.id == ev_uuid,
    )
    result = db.scalar(stmt)
    return bool(result)
