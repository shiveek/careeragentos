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
def setup_application_entities(db: Session, test_user1: User):
    """Fixture creating CandidateProfile, JobDescription, JobMatch, ResumeDocument, ResumeTailoringVersion, and ResumeArtifact for test_user1."""
    # Candidate Profile
    profile = CandidateProfile(
        user_id=test_user1.id,
        headline="Software Engineer Intern",
        summary="Computer Science student proficient in Python and SQL.",
        location="Bangalore",
        graduation_year=2024,
        preferred_roles="Software Engineer Intern, Backend Engineer",
    )
    db.add(profile)

    # Job Description
    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Software Engineer Intern position at Example Technologies in Bangalore.",
        role_title="Software Engineer Intern",
        company_name="Example Technologies",
        location="Bangalore",
        analyzer_version="1.0",
        model_name="mock",
    )
    db.add(jd)
    db.commit()
    db.refresh(jd)

    # Job Match
    match = JobMatch(
        user_id=test_user1.id,
        job_description_id=jd.id,
        candidate_profile_id=profile.id,
        overall_score=85.0,
        skills_score=90.0,
        required_skills_score=85.0,
        preferred_skills_score=80.0,
        education_score=90.0,
        location_score=100.0,
        role_score=85.0,
        evidence_score=90.0,
        explanation="Strong match for Software Engineer Intern role.",
    )
    db.add(match)
    db.commit()
    db.refresh(match)

    # Master Resume Document
    resume_doc = ResumeDocument(
        user_id=test_user1.id,
        title="Master Resume",
        raw_text="Shiva Shankar - Software Engineer Intern",
    )
    db.add(resume_doc)
    db.commit()
    db.refresh(resume_doc)

    # Tailoring Version
    tailoring = ResumeTailoringVersion(
        user_id=test_user1.id,
        master_resume_id=resume_doc.id,
        job_description_id=jd.id,
        match_id=match.id,
        tailored_content={"headline": "Software Engineer Intern", "skills": ["Python", "SQL"]},
        alignment_report={"score": 85},
    )
    db.add(tailoring)
    db.commit()
    db.refresh(tailoring)

    # Resume Artifact
    artifact = ResumeArtifact(
        user_id=test_user1.id,
        tailoring_version_id=tailoring.id,
        file_name="shiva_shankar_resume.pdf",
        storage_path="/storage/resume_artifacts/shiva_shankar_resume.pdf",
        file_size=10240,
        checksum="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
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
        "resume_doc": resume_doc,
        "tailoring": tailoring,
        "artifact": artifact,
    }


def test_1_application_creation(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
        "company_name": "Example Technologies",
        "role_title": "Software Engineer Intern",
        "location": "Bangalore",
        "job_url": "https://careers.example.com/jobs/intern-123",
        "source": "company_careers",
        "priority": "HIGH",
        "notes": "Referred by senior engineer.",
    }

    response = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["company_name"] == "Example Technologies"
    assert data["role_title"] == "Software Engineer Intern"
    assert data["status"] == "READY"
    assert data["priority"] == "HIGH"
    assert data["snapshot"] is not None
    assert data["snapshot"]["match_score"] == 85.0


def test_2_application_relationship_validation(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    fake_id = str(uuid.uuid4())

    payload = {
        "job_description_id": fake_id,
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    response = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    assert response.status_code == 404


def test_3_missing_candidate_profile(client: TestClient, auth_headers_user2: dict[str, str], db: Session, test_user2: User):
    # test_user2 has no CandidateProfile
    jd = JobDescription(
        user_id=test_user2.id,
        raw_description="Test JD",
        analyzer_version="1.0",
        model_name="mock",
    )
    db.add(jd)
    db.commit()

    match = JobMatch(
        user_id=test_user2.id,
        job_description_id=jd.id,
        candidate_profile_id=uuid.uuid4(),
        overall_score=80.0,
        skills_score=80.0,
        required_skills_score=80.0,
        preferred_skills_score=80.0,
        education_score=80.0,
        location_score=80.0,
        role_score=80.0,
        evidence_score=80.0,
        explanation="Test",
    )
    db.add(match)
    db.commit()

    resume_doc = ResumeDocument(user_id=test_user2.id, title="Test", raw_text="Test")
    db.add(resume_doc)
    db.commit()

    tailoring = ResumeTailoringVersion(
        user_id=test_user2.id,
        master_resume_id=resume_doc.id,
        job_description_id=jd.id,
        match_id=match.id,
        tailored_content={},
        alignment_report={},
    )
    db.add(tailoring)
    db.commit()

    payload = {
        "job_description_id": str(jd.id),
        "match_id": str(match.id),
        "tailoring_version_id": str(tailoring.id),
    }
    app_resp = client.post("/api/v1/applications", json=payload, headers=auth_headers_user2)
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers_user2)
    assert prep_resp.status_code == 200
    prep_data = prep_resp.json()
    assert prep_data["ready"] is False
    assert "candidate_profile" in prep_data["missing_requirements"]


def test_4_missing_resume_artifact(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        # resume_artifact_id omitted
    }
    app_resp = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    assert prep_resp.status_code == 200
    prep_data = prep_resp.json()
    assert prep_data["ready"] is False
    assert "resume_artifact" in prep_data["missing_requirements"]


def test_5_readiness_calculation(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_resp = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    app_id = app_resp.json()["id"]

    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    assert prep_resp.status_code == 200
    prep_data = prep_resp.json()
    assert prep_data["ready"] is True
    assert prep_data["missing_requirements"] == []
    assert prep_data["task_id"] is not None


def test_6_valid_state_transition(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_resp = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    app_id = app_resp.json()["id"]

    # READY -> PREPARED
    tr1 = client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "PREPARED"}, headers=auth_headers)
    assert tr1.status_code == 200
    assert tr1.json()["status"] == "PREPARED"

    # PREPARED -> NEEDS_ACTION
    tr2 = client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "NEEDS_ACTION"}, headers=auth_headers)
    assert tr2.status_code == 200
    assert tr2.json()["status"] == "NEEDS_ACTION"

    # NEEDS_ACTION -> SUBMITTED
    tr3 = client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "SUBMITTED"}, headers=auth_headers)
    assert tr3.status_code == 200
    assert tr3.json()["status"] == "SUBMITTED"
    assert tr3.json()["applied_at"] is not None


def test_7_invalid_state_transition(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_resp = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    app_id = app_resp.json()["id"]

    # READY -> OFFER (Invalid)
    resp = client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "OFFER"}, headers=auth_headers)
    assert resp.status_code == 400
    assert "Invalid state transition" in resp.json()["detail"]


def test_8_event_creation(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_resp = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    app_id = app_resp.json()["id"]

    events_resp = client.get(f"/api/v1/applications/{app_id}/events", headers=auth_headers)
    assert events_resp.status_code == 200
    events = events_resp.json()
    assert len(events) >= 1
    assert events[0]["event_type"] == "APPLICATION_CREATED"


def test_9_event_immutability(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_resp = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    app_id = app_resp.json()["id"]

    # Verify no POST/PUT/PATCH/DELETE endpoints exist for events
    assert client.post(f"/api/v1/applications/{app_id}/events", json={}, headers=auth_headers).status_code in (404, 405)
    assert client.delete(f"/api/v1/applications/{app_id}/events", headers=auth_headers).status_code in (404, 405)


def test_10_answer_creation(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    ans_payload = {
        "question": "Are you authorized to work in India?",
        "answer": "Yes",
        "verified": True,
    }
    ans_resp = client.post(f"/api/v1/applications/{app_id}/answers", json=ans_payload, headers=auth_headers)
    assert ans_resp.status_code == 201
    assert ans_resp.json()["question"] == "Are you authorized to work in India?"
    assert ans_resp.json()["verified"] is True


def test_11_answer_update(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    ans_id = client.post(
        f"/api/v1/applications/{app_id}/answers",
        json={"question": "Years of Python experience?", "answer": "1"},
        headers=auth_headers,
    ).json()["id"]

    upd_resp = client.patch(
        f"/api/v1/applications/{app_id}/answers/{ans_id}",
        json={"answer": "2", "verified": True},
        headers=auth_headers,
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["answer"] == "2"
    assert upd_resp.json()["verified"] is True


def test_12_answer_deletion(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    ans_id = client.post(
        f"/api/v1/applications/{app_id}/answers",
        json={"question": "Salary expectation?", "answer": "$100k"},
        headers=auth_headers,
    ).json()["id"]

    del_resp = client.delete(f"/api/v1/applications/{app_id}/answers/{ans_id}", headers=auth_headers)
    assert del_resp.status_code == 204

    list_resp = client.get(f"/api/v1/applications/{app_id}/answers", headers=auth_headers)
    assert len(list_resp.json()) == 0


def test_13_task_creation(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    task_id = prep_resp.json()["task_id"]
    assert task_id is not None


def test_14_task_retrieval(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    task_id = prep_resp.json()["task_id"]

    get_task_resp = client.get(f"/api/v1/application-tasks/{task_id}", headers=auth_headers)
    assert get_task_resp.status_code == 200
    assert get_task_resp.json()["id"] == task_id
    assert get_task_resp.json()["task_type"] == "PREPARE_APPLICATION"


def test_15_task_cancellation(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    task_id = prep_resp.json()["task_id"]

    cancel_resp = client.post(f"/api/v1/application-tasks/{task_id}/cancel", headers=auth_headers)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "CANCELLED"


def test_16_human_checkpoint(db: Session, client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    from app.services.application_service import ApplicationService
    task = ApplicationService.create_task(
        db=db,
        application_id=uuid.UUID(app_id),
        user_id=entities["user"].id,
        task_type="FILL_APPLICATION",
        payload={"reason": "CAPTCHA_ENCOUNTERED"},
        requires_human_action=True,
    )
    assert task.requires_human_action is True
    assert task.status == "WAITING_FOR_HUMAN"


def test_17_duplicate_detection(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "company_name": "Example Technologies",
        "role_title": "Software Engineer Intern",
        "job_url": "https://careers.example.com/jobs/123",
    }
    resp1 = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    assert resp1.status_code == 201

    resp2 = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    assert resp2.status_code == 409
    assert "active application already exists" in resp2.json()["detail"]


def test_18_same_company_different_role(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    p1 = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "company_name": "Example Technologies",
        "role_title": "Software Engineer Intern",
        "job_url": "https://careers.example.com/jobs/123",
    }
    assert client.post("/api/v1/applications", json=p1, headers=auth_headers).status_code == 201

    p2 = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "company_name": "Example Technologies",
        "role_title": "Backend Engineer Intern",
        "job_url": "https://careers.example.com/jobs/456",
    }
    assert client.post("/api/v1/applications", json=p2, headers=auth_headers).status_code == 201


def test_19_snapshot_creation(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
        "company_name": "Example Technologies",
        "role_title": "Software Engineer Intern",
    }
    resp = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    snapshot = resp.json()["snapshot"]
    assert snapshot["company_name"] == "Example Technologies"
    assert snapshot["role_title"] == "Software Engineer Intern"
    assert snapshot["match_score"] == 85.0
    assert snapshot["resume_artifact_id"] == str(entities["artifact"].id)


def test_20_application_listing(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "company_name": "Acme Corp",
        "role_title": "Frontend Engineer",
    }
    client.post("/api/v1/applications", json=payload, headers=auth_headers)

    resp = client.get("/api/v1/applications", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_21_application_retrieval(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    get_resp = client.get(f"/api/v1/applications/{app_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == app_id


def test_22_application_notes(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "notes": "Initial note.",
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    patch_resp = client.patch(f"/api/v1/applications/{app_id}", json={"notes": "Updated note."}, headers=auth_headers)
    assert patch_resp.status_code == 200
    assert patch_resp.json()["notes"] == "Updated note."


def test_23_application_deletion_archive(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    del_resp = client.delete(f"/api/v1/applications/{app_id}", headers=auth_headers)
    assert del_resp.status_code == 204

    get_resp = client.get(f"/api/v1/applications/{app_id}", headers=auth_headers)
    assert get_resp.status_code == 404


def test_24_cross_user_application_isolation(client: TestClient, auth_headers: dict[str, str], auth_headers_user2: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    # User 2 cannot access User 1's application
    assert client.get(f"/api/v1/applications/{app_id}", headers=auth_headers_user2).status_code == 404


def test_25_cross_user_event_isolation(client: TestClient, auth_headers: dict[str, str], auth_headers_user2: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    assert client.get(f"/api/v1/applications/{app_id}/events", headers=auth_headers_user2).status_code == 404


def test_26_cross_user_answer_isolation(client: TestClient, auth_headers: dict[str, str], auth_headers_user2: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    assert client.get(f"/api/v1/applications/{app_id}/answers", headers=auth_headers_user2).status_code == 404


def test_27_cross_user_task_isolation(client: TestClient, auth_headers: dict[str, str], auth_headers_user2: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]
    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    task_id = prep_resp.json()["task_id"]

    assert client.get(f"/api/v1/application-tasks/{task_id}", headers=auth_headers_user2).status_code == 404


def test_28_invalid_jd_ownership(client: TestClient, auth_headers_user2: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    # User 2 trying to use User 1's JD
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    resp = client.post("/api/v1/applications", json=payload, headers=auth_headers_user2)
    assert resp.status_code == 404


def test_29_invalid_match_ownership(client: TestClient, auth_headers_user2: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    resp = client.post("/api/v1/applications", json=payload, headers=auth_headers_user2)
    assert resp.status_code == 404


def test_30_invalid_tailoring_ownership(client: TestClient, auth_headers_user2: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
    }
    resp = client.post("/api/v1/applications", json=payload, headers=auth_headers_user2)
    assert resp.status_code == 404


def test_31_invalid_artifact_ownership(client: TestClient, auth_headers_user2: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    resp = client.post("/api/v1/applications", json=payload, headers=auth_headers_user2)
    assert resp.status_code == 404


def test_32_runner_task_payload(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
        "job_url": "https://careers.example.com/jobs/123",
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    task_id = prep_resp.json()["task_id"]

    task_data = client.get(f"/api/v1/application-tasks/{task_id}", headers=auth_headers).json()
    assert task_data["payload"]["task_type"] == "PREPARE_APPLICATION"
    assert task_data["payload"]["application_id"] == app_id
    assert task_data["payload"]["job_url"] == "https://careers.example.com/jobs/123"
    assert task_data["payload"]["resume_artifact_id"] == str(entities["artifact"].id)


def test_33_status_history_integrity(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "PREPARED"}, headers=auth_headers)
    client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "NEEDS_ACTION"}, headers=auth_headers)

    events = client.get(f"/api/v1/applications/{app_id}/events", headers=auth_headers).json()
    status_events = [e for e in events if e["event_type"] == "STATUS_CHANGED"]
    assert len(status_events) == 2
    assert status_events[0]["previous_status"] == "READY"
    assert status_events[0]["new_status"] == "PREPARED"
    assert status_events[1]["previous_status"] == "PREPARED"
    assert status_events[1]["new_status"] == "NEEDS_ACTION"


def test_34_valid_terminal_state_behavior(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    # Transition READY -> WITHDRAWN (Terminal state)
    tr1 = client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "WITHDRAWN"}, headers=auth_headers)
    assert tr1.status_code == 200
    assert tr1.json()["status"] == "WITHDRAWN"

    # WITHDRAWN -> CLOSED
    tr2 = client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "CLOSED"}, headers=auth_headers)
    assert tr2.status_code == 200
    assert tr2.json()["status"] == "CLOSED"


def test_35_invalid_terminal_transition(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
    }
    app_id = client.post("/api/v1/applications", json=payload, headers=auth_headers).json()["id"]

    # Transition READY -> REJECTED -> SUBMITTED (Invalid)
    client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "REJECTED"}, headers=auth_headers)
    
    resp = client.post(f"/api/v1/applications/{app_id}/transition", json={"new_status": "SUBMITTED"}, headers=auth_headers)
    assert resp.status_code == 400
    assert "Invalid state transition" in resp.json()["detail"]


def test_36_full_end_to_end_test_scenario(client: TestClient, auth_headers: dict[str, str], setup_application_entities: dict):
    """
    End-to-end Section 21 Test Scenario:
    Candidate: Shiva Shankar
    Job: Software Engineer Intern
    Company: Example Technologies
    Location: Bangalore
    Source: company_careers
    Initial state: READY
    POST /prepare -> ready=true, task PREPARE_APPLICATION
    Transition READY -> PREPARED -> NEEDS_ACTION (stops before SUBMITTED)
    """
    entities = setup_application_entities
    payload = {
        "job_description_id": str(entities["jd"].id),
        "match_id": str(entities["match"].id),
        "tailoring_version_id": str(entities["tailoring"].id),
        "resume_artifact_id": str(entities["artifact"].id),
        "company_name": "Example Technologies",
        "role_title": "Software Engineer Intern",
        "location": "Bangalore",
        "source": "company_careers",
    }

    # 1. Create Application
    create_resp = client.post("/api/v1/applications", json=payload, headers=auth_headers)
    assert create_resp.status_code == 201
    app_data = create_resp.json()
    app_id = app_data["id"]
    assert app_data["status"] == "READY"
    assert app_data["company_name"] == "Example Technologies"
    assert app_data["role_title"] == "Software Engineer Intern"

    # 2. Prepare Application
    prep_resp = client.post(f"/api/v1/applications/{app_id}/prepare", headers=auth_headers)
    assert prep_resp.status_code == 200
    prep_data = prep_resp.json()
    assert prep_data["ready"] is True
    assert prep_data["missing_requirements"] == []
    assert prep_data["task_id"] is not None

    # 3. Verify status automatically updated to PREPARED
    get_resp = client.get(f"/api/v1/applications/{app_id}", headers=auth_headers)
    assert get_resp.json()["status"] == "PREPARED"

    # 4. Transition PREPARED -> NEEDS_ACTION
    trans_resp = client.post(
        f"/api/v1/applications/{app_id}/transition",
        json={"new_status": "NEEDS_ACTION", "message": "Awaiting human action for CAPTCHA/MFA"},
        headers=auth_headers,
    )
    assert trans_resp.status_code == 200
    assert trans_resp.json()["status"] == "NEEDS_ACTION"

    # Verify status is NEEDS_ACTION and NOT automatically SUBMITTED
    final_app = client.get(f"/api/v1/applications/{app_id}", headers=auth_headers).json()
    assert final_app["status"] == "NEEDS_ACTION"
    assert final_app["status"] != "SUBMITTED"
