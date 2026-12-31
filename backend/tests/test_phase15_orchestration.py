import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.job_discovery import JobListing
from app.models.application import Application, ApplicationTask
from app.models.candidate import CandidateProfile, CandidateSkill
from app.services.application_orchestrator import ApplicationOrchestrator
from app.services.application_answers import ApplicationAnswerService
from app.models.user import User


def test_1_evidence_grounded_answers(db: Session, test_user1: User):
    # Setup profile & skills
    profile = CandidateProfile(user_id=test_user1.id, headline="Senior Engineer", summary="Expert in automation.")
    db.add(profile)
    db.commit()
    db.refresh(profile)

    skill = CandidateSkill(candidate_profile_id=profile.id, skill_name="Python", proficiency="EXPERT")
    db.add(skill)
    db.commit()

    # Create dummy application
    listing = JobListing(user_id=test_user1.id, company_name="Acme", title="Python Engineer", description="Need Python expert.", raw_text_hash="hash1")
    db.add(listing)
    db.commit()

    app_obj = ApplicationOrchestrator.prepare_application_pipeline(db, test_user1.id, listing.id)

    # Verify answers
    questions = ["Full Name", "Skill experience", "Are you a licensed pilot?"]
    answers = ApplicationAnswerService.generate_answers_for_application(db, test_user1.id, app_obj, questions)

    assert len(answers) == 3
    # Verified answer
    assert answers[0].verified is True
    # Unknown ungrounded question MUST NOT BE INVENTED
    assert "UNKNOWN" in answers[2].answer
    assert answers[2].verified is False
    assert answers[2].requires_review is True


def test_2_user_approval_gate_enforcement(db: Session, client: TestClient, auth_headers: dict[str, str], test_user1: User):
    listing = JobListing(user_id=test_user1.id, company_name="Approval Corp", title="Backend Engineer", description="Backend engineer role.", raw_text_hash="hash2")
    db.add(listing)
    db.commit()

    app_obj = ApplicationOrchestrator.prepare_application_pipeline(db, test_user1.id, listing.id)
    assert app_obj.is_approved is False

    # 1. Candidate explicitly approves application
    approve_resp = client.post(f"/api/v1/applications/{app_obj.id}/approve", headers=auth_headers)
    assert approve_resp.status_code == 200
    assert approve_resp.json()["is_approved"] is True
    assert approve_resp.json()["status"] == "USER_APPROVED"

    # 2. Invalidate approval when material data changes
    ApplicationOrchestrator.invalidate_approval_if_modified(db, app_obj, reason="Resume artifact re-rendered")
    db.refresh(app_obj)
    assert app_obj.is_approved is False
    assert app_obj.status == "READY_FOR_USER_APPROVAL"


def test_3_end_to_end_orchestration_to_runner(db: Session, client: TestClient, auth_headers: dict[str, str], test_user1: User):
    # 1. Job Discovered
    listing = JobListing(user_id=test_user1.id, company_name="Orchestrator Corp", title="Fullstack Developer", description="React Python PostgreSQL.", raw_text_hash="hash3")
    db.add(listing)
    db.commit()

    # 2. Pipeline orchestration
    app_obj = ApplicationOrchestrator.prepare_application_pipeline(db, test_user1.id, listing.id)
    assert app_obj.status == "READY_FOR_USER_APPROVAL"

    # 3. User approval
    client.post(f"/api/v1/applications/{app_obj.id}/approve", headers=auth_headers)

    # 4. Queue task
    prep_resp = client.post(f"/api/v1/applications/{app_obj.id}/prepare", headers=auth_headers)
    assert prep_resp.status_code == 200
    task_id = prep_resp.json()["task_id"]
    assert task_id is not None

    # 5. Local Runner claims & completes task
    reg = client.post("/api/v1/runners/register", json={"name": "P15 Runner"}, headers=auth_headers).json()
    r_headers = {"X-Runner-Token": reg["runner_token"]}

    claim = client.post("/api/v1/runner/tasks/claim", json={"runner_id": reg["runner_id"]}, headers=r_headers)
    assert claim.status_code == 200
    assert claim.json()["id"] == task_id

    # Report completion
    res = client.post(f"/api/v1/runner/tasks/{task_id}/result", json={"runner_id": reg["runner_id"], "status": "COMPLETED"}, headers=r_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "COMPLETED"
