import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.candidate import CandidateProfile
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.resume import ResumeDocument, ResumeTailoringVersion
from app.models.resume_artifact import ResumeArtifact
from app.models.user import User


@pytest.fixture
def setup_runner_entities(db: Session, test_user1: User):
    """Setup full application entities for test_user1 to create queued tasks."""
    profile = CandidateProfile(
        user_id=test_user1.id,
        headline="Software Engineer",
        summary="Experienced in Python and SQL.",
        location="Bangalore",
    )
    db.add(profile)

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Software Engineer position.",
        role_title="Software Engineer",
        company_name="Example Tech",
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
        overall_score=90.0,
        skills_score=90.0,
        required_skills_score=90.0,
        preferred_skills_score=90.0,
        education_score=90.0,
        location_score=90.0,
        role_score=90.0,
        evidence_score=90.0,
        explanation="Strong fit",
    )
    db.add(match)
    db.commit()
    db.refresh(match)

    resume_doc = ResumeDocument(user_id=test_user1.id, title="Master Resume", raw_text="Master")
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
        file_name="resume.pdf",
        storage_path="/tmp/resume.pdf",
        file_size=1024,
        checksum="abcd",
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


def test_1_runner_registration(client: TestClient, auth_headers: dict[str, str]):
    payload = {
        "name": "Shiva PC Runner",
        "platform": "Windows-11",
        "version": "0.1.0",
    }
    response = client.post("/api/v1/runners/register", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Shiva PC Runner"
    assert data["runner_token"].startswith("ca_runner_")
    assert data["status"] == "OFFLINE"


def test_2_runner_listing(client: TestClient, auth_headers: dict[str, str]):
    client.post("/api/v1/runners/register", json={"name": "Runner 1"}, headers=auth_headers)
    client.post("/api/v1/runners/register", json={"name": "Runner 2"}, headers=auth_headers)

    response = client.get("/api/v1/runners", headers=auth_headers)
    assert response.status_code == 200
    runners = response.json()
    assert len(runners) >= 2


def test_3_runner_retrieval(client: TestClient, auth_headers: dict[str, str]):
    reg_resp = client.post("/api/v1/runners/register", json={"name": "Test Runner"}, headers=auth_headers)
    runner_id = reg_resp.json()["runner_id"]

    get_resp = client.get(f"/api/v1/runners/{runner_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == runner_id


def test_4_runner_heartbeat(client: TestClient, auth_headers: dict[str, str]):
    reg_resp = client.post("/api/v1/runners/register", json={"name": "Heartbeat Runner"}, headers=auth_headers)
    data = reg_resp.json()
    runner_id = data["runner_id"]
    token = data["runner_token"]

    runner_headers = {"X-Runner-Token": token}
    hb_resp = client.post(f"/api/v1/runners/{runner_id}/heartbeat", headers=runner_headers)
    assert hb_resp.status_code == 200
    hb_data = hb_resp.json()
    assert hb_data["status"] == "ONLINE"
    assert hb_data["last_seen_at"] is not None


def test_5_runner_revocation(client: TestClient, auth_headers: dict[str, str]):
    reg_resp = client.post("/api/v1/runners/register", json={"name": "Revoke Runner"}, headers=auth_headers)
    runner_id = reg_resp.json()["runner_id"]

    rev_resp = client.post(f"/api/v1/runners/{runner_id}/revoke", headers=auth_headers)
    assert rev_resp.status_code == 200
    assert rev_resp.json()["status"] == "REVOKED"


def test_6_revoked_runner_auth_rejected(client: TestClient, auth_headers: dict[str, str]):
    reg_resp = client.post("/api/v1/runners/register", json={"name": "To Revoke"}, headers=auth_headers)
    data = reg_resp.json()
    runner_id = data["runner_id"]
    token = data["runner_token"]

    client.post(f"/api/v1/runners/{runner_id}/revoke", headers=auth_headers)

    runner_headers = {"X-Runner-Token": token}
    hb_resp = client.post(f"/api/v1/runners/{runner_id}/heartbeat", headers=runner_headers)
    assert hb_resp.status_code == 401
    assert "revoked" in hb_resp.json()["detail"].lower()


def test_7_task_claim_and_result_flow(client: TestClient, auth_headers: dict[str, str], setup_runner_entities: dict):
    entities = setup_runner_entities

    # Register runner
    reg = client.post("/api/v1/runners/register", json={"name": "Worker 1"}, headers=auth_headers).json()
    runner_id = reg["runner_id"]
    token = reg["runner_token"]
    runner_headers = {"X-Runner-Token": token}

    # Create application & prepare to generate queued task
    app_payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_resp = client.post("/api/v1/applications", json=app_payload, headers=auth_headers)
    app_id = app_resp.json()["id"]

    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    task_id = prep_resp.json()["task_id"]

    # Claim task
    claim_resp = client.post("/api/v1/runner/tasks/claim", json={"runner_id": runner_id}, headers=runner_headers)
    assert claim_resp.status_code == 200
    claimed_task = claim_resp.json()
    assert claimed_task is not None
    assert claimed_task["id"] == task_id
    assert claimed_task["status"] == "ASSIGNED"

    # Task heartbeat
    hb_resp = client.post(f"/api/v1/runner/tasks/{task_id}/heartbeat", json={"runner_id": runner_id, "current_state": "processing"}, headers=runner_headers)
    assert hb_resp.status_code == 200
    assert hb_resp.json()["status"] == "RUNNING"

    # Submit task result SUCCESS
    res_resp = client.post(
        f"/api/v1/runner/tasks/{task_id}/result",
        json={"runner_id": runner_id, "status": "COMPLETED", "result": {"outcome": "SUCCESS"}},
        headers=runner_headers,
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["status"] == "COMPLETED"

    # Verify application status advanced to PREPARED
    app_after = client.get(f"/api/v1/applications/{app_id}", headers=auth_headers).json()
    assert app_after["status"] == "PREPARED"


def test_8_task_result_waiting_for_human(client: TestClient, auth_headers: dict[str, str], setup_runner_entities: dict):
    entities = setup_runner_entities

    reg = client.post("/api/v1/runners/register", json={"name": "Worker 2"}, headers=auth_headers).json()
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
    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    task_id = prep_resp.json()["task_id"]

    client.post("/api/v1/runner/tasks/claim", json={"runner_id": runner_id}, headers=runner_headers)

    # Submit status WAITING_FOR_HUMAN
    res_resp = client.post(
        f"/api/v1/runner/tasks/{task_id}/result",
        json={
            "runner_id": runner_id,
            "status": "WAITING_FOR_HUMAN",
            "requires_human_action": True,
            "error_message": "CAPTCHA challenge encountered.",
        },
        headers=runner_headers,
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["status"] == "WAITING_FOR_HUMAN"
    assert res_resp.json()["requires_human_action"] is True

    # Application status must be NEEDS_ACTION
    app_after = client.get(f"/api/v1/applications/{app_id}", headers=auth_headers).json()
    assert app_after["status"] == "NEEDS_ACTION"


def test_9_cross_user_runner_isolation(client: TestClient, auth_headers: dict[str, str], auth_headers_user2: dict[str, str]):
    reg = client.post("/api/v1/runners/register", json={"name": "User 1 Runner"}, headers=auth_headers).json()
    runner_id = reg["runner_id"]

    # User 2 cannot access User 1's runner
    get_resp = client.get(f"/api/v1/runners/{runner_id}", headers=auth_headers_user2)
    assert get_resp.status_code == 404

    # User 2 cannot revoke User 1's runner
    rev_resp = client.post(f"/api/v1/runners/{runner_id}/revoke", headers=auth_headers_user2)
    assert rev_resp.status_code == 404
