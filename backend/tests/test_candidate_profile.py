from uuid import uuid4
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.candidate import (
    CandidateEvidence,
    CandidateProfile,
    CandidateProject,
    CandidateSkill,
)
from app.models.user import User
from app.services.evidence_service import (
    get_evidence_for_skill,
    get_projects_for_skill,
    has_skill,
    is_evidence_verified,
)


def test_candidate_profile_crud_and_duplicate(
    client: TestClient,
    auth_headers_user1: dict[str, str],
):
    # 1. Profile Creation
    create_payload = {
        "headline": "Senior Software Engineer",
        "summary": "Experienced full-stack engineer specializing in Python & FastAPI",
        "location": "San Francisco, CA",
        "graduation_year": 2022,
        "preferred_roles": "Backend Lead, AI Engineer",
    }
    response = client.post(
        "/api/v1/candidate-profile",
        json=create_payload,
        headers=auth_headers_user1,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["headline"] == create_payload["headline"]
    assert "id" in data
    assert "user_id" in data

    profile_id = data["id"]

    # 2. Duplicate Profile Prevention (409 Conflict)
    dup_response = client.post(
        "/api/v1/candidate-profile",
        json=create_payload,
        headers=auth_headers_user1,
    )
    assert dup_response.status_code == 409

    # 3. Profile Retrieval
    get_response = client.get(
        "/api/v1/candidate-profile",
        headers=auth_headers_user1,
    )
    assert get_response.status_code == 200
    assert get_response.json()["id"] == profile_id

    # 4. Profile Update
    update_payload = {"headline": "Staff AI Engineer", "location": "Remote"}
    put_response = client.put(
        "/api/v1/candidate-profile",
        json=update_payload,
        headers=auth_headers_user1,
    )
    assert put_response.status_code == 200
    updated_data = put_response.json()
    assert updated_data["headline"] == "Staff AI Engineer"
    assert updated_data["location"] == "Remote"
    assert updated_data["summary"] == create_payload["summary"]


def test_skills_crud(
    client: TestClient,
    auth_headers_user1: dict[str, str],
):
    # Setup profile first
    client.post(
        "/api/v1/candidate-profile",
        json={"headline": "Software Engineer"},
        headers=auth_headers_user1,
    )

    # 1. Skill Creation
    skill_res = client.post(
        "/api/v1/candidate-profile/skills",
        json={"skill_name": "Python", "proficiency": "Expert"},
        headers=auth_headers_user1,
    )
    assert skill_res.status_code == 201
    skill_data = skill_res.json()
    assert skill_data["skill_name"] == "Python"
    skill_id = skill_data["id"]

    # List skills
    list_res = client.get(
        "/api/v1/candidate-profile/skills",
        headers=auth_headers_user1,
    )
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # 2. Skill Update
    update_res = client.put(
        f"/api/v1/candidate-profile/skills/{skill_id}",
        json={"proficiency": "Master"},
        headers=auth_headers_user1,
    )
    assert update_res.status_code == 200
    assert update_res.json()["proficiency"] == "Master"

    # 3. Skill Deletion
    del_res = client.delete(
        f"/api/v1/candidate-profile/skills/{skill_id}",
        headers=auth_headers_user1,
    )
    assert del_res.status_code == 204

    # Verify deleted
    list_after_res = client.get(
        "/api/v1/candidate-profile/skills",
        headers=auth_headers_user1,
    )
    assert len(list_after_res.json()) == 0


def test_projects_crud(
    client: TestClient,
    auth_headers_user1: dict[str, str],
):
    client.post(
        "/api/v1/candidate-profile",
        json={"headline": "Software Engineer"},
        headers=auth_headers_user1,
    )

    # 1. Project Creation
    project_payload = {
        "name": "CareerAgentOS",
        "description": "AI Job Matcher & Resume Engine",
        "technologies": "FastAPI, PostgreSQL, Redis, Python",
        "github_url": "https://github.com/example/careeragentos",
        "project_url": "https://careeragent.os",
    }
    create_res = client.post(
        "/api/v1/candidate-profile/projects",
        json=project_payload,
        headers=auth_headers_user1,
    )
    assert create_res.status_code == 201
    proj_data = create_res.json()
    assert proj_data["name"] == "CareerAgentOS"
    project_id = proj_data["id"]

    # 2. Project Update
    update_res = client.put(
        f"/api/v1/candidate-profile/projects/{project_id}",
        json={"name": "CareerAgentOS v2"},
        headers=auth_headers_user1,
    )
    assert update_res.status_code == 200
    assert update_res.json()["name"] == "CareerAgentOS v2"

    # 3. Project Deletion
    del_res = client.delete(
        f"/api/v1/candidate-profile/projects/{project_id}",
        headers=auth_headers_user1,
    )
    assert del_res.status_code == 204


def test_evidence_crud(
    client: TestClient,
    auth_headers_user1: dict[str, str],
):
    client.post(
        "/api/v1/candidate-profile",
        json={"headline": "Software Engineer"},
        headers=auth_headers_user1,
    )

    # 1. Evidence Creation
    evidence_payload = {
        "evidence_type": "github_repo",
        "title": "Open Source Python Contribution",
        "description": "Contributed core feature to open source repository",
        "source_reference": "https://github.com/example/repo/pull/1",
        "verified": True,
    }
    create_res = client.post(
        "/api/v1/candidate-profile/evidence",
        json=evidence_payload,
        headers=auth_headers_user1,
    )
    assert create_res.status_code == 201
    ev_data = create_res.json()
    assert ev_data["title"] == "Open Source Python Contribution"
    assert ev_data["verified"] is True
    evidence_id = ev_data["id"]

    # 2. Evidence Update
    update_res = client.put(
        f"/api/v1/candidate-profile/evidence/{evidence_id}",
        json={"title": "Updated Python Contribution"},
        headers=auth_headers_user1,
    )
    assert update_res.status_code == 200
    assert update_res.json()["title"] == "Updated Python Contribution"

    # 3. Evidence Deletion
    del_res = client.delete(
        f"/api/v1/candidate-profile/evidence/{evidence_id}",
        headers=auth_headers_user1,
    )
    assert del_res.status_code == 204


def test_unauthorized_and_cross_user_protection(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    auth_headers_user2: dict[str, str],
):
    # 1. Unauthorized access without token
    assert client.get("/api/v1/candidate-profile").status_code == 401
    assert client.post("/api/v1/candidate-profile", json={}).status_code == 401
    assert client.get("/api/v1/candidate-profile/full").status_code == 401

    # User 1 creates profile and skill
    client.post(
        "/api/v1/candidate-profile",
        json={"headline": "User 1 Profile"},
        headers=auth_headers_user1,
    )
    skill_res = client.post(
        "/api/v1/candidate-profile/skills",
        json={"skill_name": "Secret Skill User 1"},
        headers=auth_headers_user1,
    )
    user1_skill_id = skill_res.json()["id"]

    # User 2 creates profile
    client.post(
        "/api/v1/candidate-profile",
        json={"headline": "User 2 Profile"},
        headers=auth_headers_user2,
    )

    # 2. Cross-user isolation checks: User 2 trying to update or delete User 1's skill
    user2_update_res = client.put(
        f"/api/v1/candidate-profile/skills/{user1_skill_id}",
        json={"skill_name": "Hacked Skill"},
        headers=auth_headers_user2,
    )
    assert user2_update_res.status_code == 404

    user2_del_res = client.delete(
        f"/api/v1/candidate-profile/skills/{user1_skill_id}",
        headers=auth_headers_user2,
    )
    assert user2_del_res.status_code == 404


def test_database_cascade_behavior(db: Session, test_user1: User):
    # Create profile and child entities
    profile = CandidateProfile(user_id=test_user1.id, headline="Cascade Test")
    db.add(profile)
    db.commit()
    db.refresh(profile)

    skill = CandidateSkill(candidate_profile_id=profile.id, skill_name="Cascade Skill")
    project = CandidateProject(candidate_profile_id=profile.id, name="Cascade Project")
    evidence = CandidateEvidence(
        candidate_profile_id=profile.id,
        evidence_type="certificate",
        title="Cascade Certificate",
        description="Test description",
    )
    db.add_all([skill, project, evidence])
    db.commit()

    skill_id = skill.id
    project_id = project.id
    evidence_id = evidence.id

    # Delete User
    db.delete(test_user1)
    db.commit()

    # Verify cascading deletes
    assert db.scalar(select(CandidateProfile).where(CandidateProfile.id == profile.id)) is None
    assert db.scalar(select(CandidateSkill).where(CandidateSkill.id == skill_id)) is None
    assert db.scalar(select(CandidateProject).where(CandidateProject.id == project_id)) is None
    assert db.scalar(select(CandidateEvidence).where(CandidateEvidence.id == evidence_id)) is None


def test_full_candidate_knowledge_base_and_evidence_service(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    db: Session,
):
    # Create profile
    prof_res = client.post(
        "/api/v1/candidate-profile",
        json={
            "headline": "Lead AI Engineer",
            "summary": "Building autonomous job application agents",
            "location": "San Francisco, CA",
        },
        headers=auth_headers_user1,
    )
    assert prof_res.status_code == 201

    # Add 3 skills
    s1 = client.post("/api/v1/candidate-profile/skills", json={"skill_name": "Python", "proficiency": "Expert"}, headers=auth_headers_user1).json()
    s2 = client.post("/api/v1/candidate-profile/skills", json={"skill_name": "FastAPI", "proficiency": "Advanced"}, headers=auth_headers_user1).json()
    s3 = client.post("/api/v1/candidate-profile/skills", json={"skill_name": "SQLAlchemy", "proficiency": "Advanced"}, headers=auth_headers_user1).json()

    # Add 2 projects
    p1 = client.post(
        "/api/v1/candidate-profile/projects",
        json={
            "name": "CareerAgentOS",
            "description": "Autonomous AI job matcher built with FastAPI and Python",
            "technologies": "Python, FastAPI, PostgreSQL",
            "github_url": "https://github.com/example/careeragentos",
        },
        headers=auth_headers_user1,
    ).json()

    p2 = client.post(
        "/api/v1/candidate-profile/projects",
        json={
            "name": "Portfolio App",
            "description": "Personal developer portfolio website",
            "technologies": "React, Tailwind",
            "project_url": "https://developer.me",
        },
        headers=auth_headers_user1,
    ).json()

    # Add 3 evidence records
    e1 = client.post(
        "/api/v1/candidate-profile/evidence",
        json={
            "evidence_type": "github_repo",
            "title": "CareerAgentOS Main Repository",
            "description": "Full production Python codebase for autonomous career OS",
            "source_reference": "https://github.com/example/careeragentos",
            "verified": True,
        },
        headers=auth_headers_user1,
    ).json()

    e2 = client.post(
        "/api/v1/candidate-profile/evidence",
        json={
            "evidence_type": "certificate",
            "title": "Python Specialist Certification",
            "description": "Verified certification in advanced Python engineering",
            "source_reference": "https://certs.org/123",
            "verified": True,
        },
        headers=auth_headers_user1,
    ).json()

    e3 = client.post(
        "/api/v1/candidate-profile/evidence",
        json={
            "evidence_type": "resume_section",
            "title": "FastAPI Microservices Experience",
            "description": "Built scalable FastAPI backends for 50k DAU",
            "verified": False,
        },
        headers=auth_headers_user1,
    ).json()

    # Fetch /api/v1/candidate-profile/full
    full_res = client.get("/api/v1/candidate-profile/full", headers=auth_headers_user1)
    assert full_res.status_code == 200
    kb = full_res.json()
    assert kb["profile"]["headline"] == "Lead AI Engineer"
    assert len(kb["skills"]) == 3
    assert len(kb["projects"]) == 2
    assert len(kb["evidence"]) == 3

    # Test evidence service helper functions directly
    profile_id = prof_res.json()["id"]
    assert has_skill(db, profile_id, "Python") is True
    assert has_skill(db, profile_id, "python") is True
    assert has_skill(db, profile_id, "Rust") is False

    python_projects = get_projects_for_skill(db, profile_id, "Python")
    assert len(python_projects) == 1
    assert python_projects[0].name == "CareerAgentOS"

    python_evidence = get_evidence_for_skill(db, profile_id, "Python")
    assert len(python_evidence) == 2  # Main Repo & Certification

    assert is_evidence_verified(db, e1["id"]) is True
    assert is_evidence_verified(db, e3["id"]) is False
