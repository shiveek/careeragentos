import uuid
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.application import ApplicationTask
from app.models.candidate import CandidateProfile
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.resume import ResumeDocument, ResumeTailoringVersion
from app.models.resume_artifact import ResumeArtifact
from app.models.user import User


@pytest.fixture
def setup_p12_entities(db: Session, test_user1: User):
    """Setup entities for Phase 12 integration testing."""
    profile = CandidateProfile(
        user_id=test_user1.id,
        headline="Systems Engineer",
        summary="Specialized in cloud and automation.",
        location="Bangalore",
    )
    db.add(profile)

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Systems Engineer position.",
        role_title="Systems Engineer",
        company_name="Cloud Corp",
        analyzer_version="1.0",
        model_name="mock",
    )
    db.add(jd)
    db.commit()
    db.refresh(jd)

    match = JobMatch(
        user_id=test_user1.id,
        job_description_id=jd.id,
        candidate_profile_id=profile.id,
        overall_score=95.0,
        skills_score=95.0,
        required_skills_score=95.0,
        preferred_skills_score=95.0,
        education_score=95.0,
        location_score=95.0,
        role_score=95.0,
        evidence_score=95.0,
        explanation="Excellent fit",
    )
    db.add(match)
    db.commit()
    db.refresh(match)

    resume_doc = ResumeDocument(user_id=test_user1.id, title="Master Resume", raw_text="Master Text")
    db.add(resume_doc)
    db.commit()
    db.refresh(resume_doc)

    tailoring = ResumeTailoringVersion(
        user_id=test_user1.id,
        master_resume_id=resume_doc.id,
        job_description_id=jd.id,
        match_id=match.id,
        tailored_content={},
        alignment_report={},
    )
    db.add(tailoring)
    db.commit()
    db.refresh(tailoring)

    artifact = ResumeArtifact(
        user_id=test_user1.id,
        tailoring_version_id=tailoring.id,
        file_name="systems_resume.pdf",
        storage_path="/tmp/systems_resume.pdf",
        file_size=2048,
        checksum="1234567890",
        status="COMPLETED",
    )
    db.add(artifact)
    db.commit()
    db.refresh(artifact)

    return {
        "user": test_user1,
        "profile": profile,
        "jd": jd,
        "match": match,
        "tailoring": tailoring,
        "artifact": artifact,
    }


def test_1_runner_enrollment_and_exchange(client: TestClient, auth_headers: dict[str, str]):
    # 1. Candidate requests runner enrollment code from dashboard
    enroll_payload = {
        "name": "Workstation Runner P12",
        "platform": "Windows-11",
        "architecture": "x86_64",
        "hostname": "DESKTOP-123",
    }
    enroll_resp = client.post("/api/v1/runners/enroll", json=enroll_payload, headers=auth_headers)
    assert enroll_resp.status_code == 201
    enroll_data = enroll_resp.json()
    assert enroll_data["enrollment_code"].startswith("ENROLL-")
    assert enroll_data["runner_id"] is not None

    code = enroll_data["enrollment_code"]

    # 2. Local runner exchanges enrollment code for scoped runner token
    exchange_resp = client.post("/api/v1/runners/exchange", json={"enrollment_code": code})
    assert exchange_resp.status_code == 200
    ex_data = exchange_resp.json()
    assert ex_data["status"] == "ONLINE"
    assert ex_data["runner_token"].startswith("ca_runner_")


def test_2_expired_enrollment_code_rejected(client: TestClient):
    resp = client.post("/api/v1/runners/exchange", json={"enrollment_code": "ENROLL-INVALIDCODE"})
    assert resp.status_code == 400
    assert "Invalid or expired enrollment code" in resp.json()["detail"]


def test_3_task_claim_with_lease_assignment(client: TestClient, auth_headers: dict[str, str], setup_p12_entities: dict):
    entities = setup_p12_entities

    # Register runner
    reg = client.post("/api/v1/runners/register", json={"name": "Lease Runner"}, headers=auth_headers).json()
    runner_id = reg["runner_id"]
    token = reg["runner_token"]
    runner_headers = {"X-Runner-Token": token}

    # Create application & prepare task
    app_payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=app_payload, headers=auth_headers).json()["id"]
    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    task_id = prep_resp.json()["task_id"]

    # Claim task
    claim_resp = client.post("/api/v1/runner/tasks/claim", json={"runner_id": runner_id}, headers=runner_headers)
    assert claim_resp.status_code == 200
    claimed = claim_resp.json()
    assert claimed["id"] == task_id
    assert claimed["status"] == "ASSIGNED"


def test_4_expired_lease_task_reclaimed(db: Session, client: TestClient, auth_headers: dict[str, str], setup_p12_entities: dict):
    entities = setup_p12_entities

    reg1 = client.post("/api/v1/runners/register", json={"name": "Crashed Runner"}, headers=auth_headers).json()
    reg2 = client.post("/api/v1/runners/register", json={"name": "Active Runner"}, headers=auth_headers).json()

    app_payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=app_payload, headers=auth_headers).json()["id"]
    task_id = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers).json()["task_id"]

    # Runner 1 claims task
    client.post("/api/v1/runner/tasks/claim", json={"runner_id": reg1["runner_id"]}, headers={"X-Runner-Token": reg1["runner_token"]})

    # Simulate expired lease in database
    task = db.scalar(pytest.importorskip("sqlalchemy").select(ApplicationTask).where(ApplicationTask.id == uuid.UUID(task_id)))
    task.lease_expires_at = datetime.now(timezone.utc) - timedelta(minutes=10)
    db.commit()

    # Runner 2 re-claims expired lease task
    claim2 = client.post("/api/v1/runner/tasks/claim", json={"runner_id": reg2["runner_id"]}, headers={"X-Runner-Token": reg2["runner_token"]})
    assert claim2.status_code == 200
    assert claim2.json() is not None
    assert claim2.json()["id"] == task_id


def test_5_idempotent_task_result(client: TestClient, auth_headers: dict[str, str], setup_p12_entities: dict):
    entities = setup_p12_entities

    reg = client.post("/api/v1/runners/register", json={"name": "Idempotent Runner"}, headers=auth_headers).json()
    runner_id = reg["runner_id"]
    token = reg["runner_token"]
    runner_headers = {"X-Runner-Token": token}

    app_payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=app_payload, headers=auth_headers).json()["id"]
    task_id = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers).json()["task_id"]
    client.post("/api/v1/runner/tasks/claim", json={"runner_id": runner_id}, headers=runner_headers)

    # Submit result SUCCESS
    res1 = client.post(f"/api/v1/runner/tasks/{task_id}/result", json={"runner_id": runner_id, "status": "COMPLETED"}, headers=runner_headers)
    assert res1.status_code == 200

    # Submit exact duplicate result SUCCESS
    res2 = client.post(f"/api/v1/runner/tasks/{task_id}/result", json={"runner_id": runner_id, "status": "COMPLETED"}, headers=runner_headers)
    assert res2.status_code == 200
    assert res2.json()["status"] == "COMPLETED"


def test_6_human_checkpoint_and_task_resume(client: TestClient, auth_headers: dict[str, str], setup_p12_entities: dict):
    entities = setup_p12_entities

    reg = client.post("/api/v1/runners/register", json={"name": "Checkpoint Runner"}, headers=auth_headers).json()
    runner_id = reg["runner_id"]
    token = reg["runner_token"]
    runner_headers = {"X-Runner-Token": token}

    app_payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=app_payload, headers=auth_headers).json()["id"]
    task_id = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers).json()["task_id"]
    client.post("/api/v1/runner/tasks/claim", json={"runner_id": runner_id}, headers=runner_headers)

    # Submit WAITING_FOR_HUMAN
    client.post(
        f"/api/v1/runner/tasks/{task_id}/result",
        json={"runner_id": runner_id, "status": "WAITING_FOR_HUMAN", "requires_human_action": True, "error_message": "MFA prompt"},
        headers=runner_headers,
    )

    # Application should be NEEDS_ACTION
    app_state = client.get(f"/api/v1/applications/{app_id}", headers=auth_headers).json()
    assert app_state["status"] == "NEEDS_ACTION"

    # Candidate resolves MFA and calls /resume
    resume_resp = client.post(f"/api/v1/application-tasks/{task_id}/resume", headers=auth_headers)
    assert resume_resp.status_code == 200
    resumed_task = resume_resp.json()
    assert resumed_task["status"] == "QUEUED"
    assert resumed_task["requires_human_action"] is False


def test_7_cross_user_resume_isolation(client: TestClient, auth_headers: dict[str, str], auth_headers_user2: dict[str, str], setup_p12_entities: dict):
    entities = setup_p12_entities

    app_payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=app_payload, headers=auth_headers).json()["id"]
    task_id = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers).json()["task_id"]

    # User 2 cannot resume User 1's task
    res_resp = client.post(f"/api/v1/application-tasks/{task_id}/resume", headers=auth_headers_user2)
    assert res_resp.status_code == 404
