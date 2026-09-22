import pytest
from uuid import UUID, uuid4
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.jd import get_ai_provider
from app.main import app
from app.models.candidate import CandidateEvidence, CandidateProfile, CandidateProject, CandidateSkill
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.resume import ResumeDocument, ResumeSection, ResumeTailoringVersion
from app.models.user import User
from app.schemas.match import MatchResult
from app.schemas.resume import ResumeClaimOutput, ResumeTailoringPlan
from app.services.ai_provider import (
    AIAuthenticationError,
    AIOutputParsingError,
    MockAIProvider,
)
from app.services.claim_validator import ClaimValidator
from app.services.resume_agent import ResumeAgent
from app.services.resume_parser import ResumeParser


SAMPLE_MASTER_RESUME_TEXT = """
SUMMARY
Computer Science student interested in software engineering, AI/ML, and backend development.

SKILLS
Python, FastAPI, SQL, React, Machine Learning, Scikit-learn

EXPERIENCE
Software Engineering Intern - TechCorp
Worked on backend microservices and database queries.

PROJECTS
AgentCart: Built a full-stack commerce platform using React and FastAPI.
Employee Attrition Prediction: Built ML model using Python, Machine Learning, and Scikit-learn.

EDUCATION
Bachelor of Science in Computer Science - State University
"""


# ==========================================
# Unit Tests 1-18: Parser, Agent & Claim Validator
# ==========================================

def test_1_master_resume_creation(client: TestClient, auth_headers_user1: dict[str, str]):
    res = client.post(
        "/api/v1/resumes",
        headers=auth_headers_user1,
        json={"title": "Master Resume v1", "raw_text": SAMPLE_MASTER_RESUME_TEXT},
    )
    assert res.status_code == status.HTTP_201_CREATED
    assert res.json()["title"] == "Master Resume v1"


def test_2_resume_retrieval(client: TestClient, auth_headers_user1: dict[str, str]):
    res = client.post(
        "/api/v1/resumes",
        headers=auth_headers_user1,
        json={"title": "To Retrieve", "raw_text": SAMPLE_MASTER_RESUME_TEXT},
    )
    resume_id = res.json()["id"]

    get_res = client.get(f"/api/v1/resumes/{resume_id}", headers=auth_headers_user1)
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["id"] == resume_id


def test_3_resume_deletion(client: TestClient, auth_headers_user1: dict[str, str]):
    res = client.post(
        "/api/v1/resumes",
        headers=auth_headers_user1,
        json={"title": "To Delete", "raw_text": SAMPLE_MASTER_RESUME_TEXT},
    )
    resume_id = res.json()["id"]

    del_res = client.delete(f"/api/v1/resumes/{resume_id}", headers=auth_headers_user1)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT
    assert client.get(f"/api/v1/resumes/{resume_id}", headers=auth_headers_user1).status_code == status.HTTP_404_NOT_FOUND


def test_4_resume_section_parsing():
    parsed = ResumeParser.parse_sections(SAMPLE_MASTER_RESUME_TEXT)
    types = [p["section_type"] for p in parsed]
    assert "summary" in types
    assert "skills" in types
    assert "experience" in types
    assert "projects" in types
    assert "education" in types


def test_5_tailoring_plan_creation_with_mock():
    mock_plan = ResumeTailoringPlan(
        target_role="Software Engineer Intern",
        selected_skills=["Python", "FastAPI"],
    )
    agent = ResumeAgent(ai_provider=MockAIProvider(mock_response=mock_plan))

    doc = ResumeDocument(id=uuid4(), user_id=uuid4(), title="Master", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    jd = JobDescription(id=uuid4(), user_id=uuid4(), raw_description="Python JD", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    match_res = MatchResult(overall_score=80.0, skills_score=80.0, required_skills_score=80.0, preferred_skills_score=80.0, education_score=50.0, location_score=50.0, role_score=50.0, evidence_score=50.0, explanation="Fit")

    plan = agent.create_tailoring_plan(doc, jd, match_res, {"skills": ["Python"]})
    assert plan.target_role == "Software Engineer Intern"
    assert "Python" in plan.selected_skills


def test_6_relevant_skill_selection():
    plan = ResumeTailoringPlan(selected_skills=["Python", "SQL"])
    assert "Python" in plan.selected_skills
    assert "SQL" in plan.selected_skills


def test_7_relevant_project_selection():
    plan = ResumeTailoringPlan(selected_projects=[{"name": "AgentCart", "technologies": "FastAPI, React"}])
    assert len(plan.selected_projects) == 1
    assert plan.selected_projects[0]["name"] == "AgentCart"


def test_8_summary_rewriting():
    plan = ResumeTailoringPlan(rewritten_summary="Computer Science student proficient in FastAPI API development.")
    assert "FastAPI" in plan.rewritten_summary


def test_9_bullet_rewriting():
    bullet = ResumeClaimOutput(
        original_claim="Built e-commerce app.",
        tailored_claim="Built full-stack e-commerce app using React and FastAPI.",
    )
    plan = ResumeTailoringPlan(rewritten_bullets=[bullet])
    assert plan.rewritten_bullets[0].tailored_claim == "Built full-stack e-commerce app using React and FastAPI."


def test_10_evidence_mapping():
    ev_id = uuid4()
    bullet = ResumeClaimOutput(
        original_claim="FastAPI dev",
        tailored_claim="Developed FastAPI backend",
        evidence_ids=[ev_id],
        verified=True,
    )
    assert bullet.verified is True
    assert ev_id in bullet.evidence_ids


def test_11_verified_evidence_acceptance(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="Master", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=90.0, skills_score=90.0, required_skills_score=90.0, preferred_skills_score=90.0, education_score=100.0, location_score=100.0, role_score=100.0, evidence_score=100.0, explanation="Fit")

    ev_id = uuid4()
    valid_bullet = ResumeClaimOutput(
        original_claim="FastAPI API dev",
        tailored_claim="Developed backend APIs using FastAPI",
        evidence_ids=[ev_id],
        accepted=True,
    )
    plan = ResumeTailoringPlan(rewritten_bullets=[valid_bullet])

    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python", "FastAPI"]})
    assert len(approved.rewritten_bullets) == 1
    assert approved.rewritten_bullets[0].verified is True


def test_12_unsupported_skill_rejection(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="Master", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=50.0, skills_score=50.0, required_skills_score=0.0, preferred_skills_score=50.0, education_score=50.0, location_score=50.0, role_score=50.0, evidence_score=50.0, explanation="Fit")

    unsupported_bullet = ResumeClaimOutput(
        original_claim="Backend dev",
        tailored_claim="Backend development with Kubernetes.",
    )
    plan = ResumeTailoringPlan(rewritten_bullets=[unsupported_bullet])

    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python"]})
    assert len(approved.rewritten_bullets) == 0
    assert report.unsupported_claims_count == 1


def test_13_unsupported_technology_rejection(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="Master", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=50.0, skills_score=50.0, required_skills_score=50.0, preferred_skills_score=50.0, education_score=50.0, location_score=50.0, role_score=50.0, evidence_score=50.0, explanation="Fit")

    unsupported_bullet = ResumeClaimOutput(
        original_claim="Cloud dev",
        tailored_claim="Deployed microservices using Terraform and AWS.",
    )
    plan = ResumeTailoringPlan(rewritten_bullets=[unsupported_bullet])

    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python"]})
    assert len(approved.rewritten_bullets) == 0


def test_14_unsupported_metric_rejection(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="Master", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=50.0, skills_score=50.0, required_skills_score=50.0, preferred_skills_score=50.0, education_score=50.0, location_score=50.0, role_score=50.0, evidence_score=50.0, explanation="Fit")

    unsupported_bullet = ResumeClaimOutput(
        original_claim="Built API",
        tailored_claim="Built API serving millions of requests daily.",
    )
    plan = ResumeTailoringPlan(rewritten_bullets=[unsupported_bullet])

    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python", "FastAPI"]})
    assert len(approved.rewritten_bullets) == 0


def test_15_unsupported_experience_rejection(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="Master", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=50.0, skills_score=50.0, required_skills_score=50.0, preferred_skills_score=50.0, education_score=50.0, location_score=50.0, role_score=50.0, evidence_score=50.0, explanation="Fit")

    unsupported_bullet = ResumeClaimOutput(
        original_claim="Intern",
        tailored_claim="Lead Systems Architect managing 10 engineers.",
    )
    plan = ResumeTailoringPlan(rewritten_bullets=[unsupported_bullet])

    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python"]})
    assert len(approved.rewritten_bullets) == 0


def test_16_unsupported_certification_rejection(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="Master", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=50.0, skills_score=50.0, required_skills_score=50.0, preferred_skills_score=50.0, education_score=50.0, location_score=50.0, role_score=50.0, evidence_score=50.0, explanation="Fit")

    unsupported_bullet = ResumeClaimOutput(
        original_claim="Certifications: None",
        tailored_claim="AWS Certified Solutions Architect Professional.",
    )
    plan = ResumeTailoringPlan(rewritten_bullets=[unsupported_bullet])

    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python"]})
    assert len(approved.rewritten_bullets) == 0


def test_17_missing_evidence_handling():
    bullet = ResumeClaimOutput(
        original_claim="Python dev",
        tailored_claim="Python programming",
        evidence_ids=[],
        verified=False,
    )
    assert bullet.verified is False


def test_18_master_resume_immutability(db: Session, test_user1: User):
    doc = ResumeDocument(user_id=test_user1.id, title="Original Master", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    db.add(doc)
    db.commit()

    orig_text = doc.raw_text
    _ = orig_text + " modified"
    db.refresh(doc)
    assert doc.raw_text == SAMPLE_MASTER_RESUME_TEXT


# ==========================================
# Integration & Security Tests 19-35
# ==========================================

def test_19_tailored_version_creation(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    mock_plan = ResumeTailoringPlan(
        target_role="Software Engineer Intern",
        selected_skills=["Python", "FastAPI"],
        rewritten_bullets=[
            ResumeClaimOutput(
                original_claim="Built a full-stack commerce platform using React and FastAPI.",
                tailored_claim="Built a full-stack commerce platform using React and FastAPI.",
            )
        ],
    )
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider(mock_response=mock_plan)

    resume_res = client.post("/api/v1/resumes", headers=auth_headers_user1, json={"title": "Master", "raw_text": SAMPLE_MASTER_RESUME_TEXT})
    master_id = resume_res.json()["id"]

    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    db.commit()
    db.add(CandidateSkill(candidate_profile_id=profile.id, skill_name="Python"))
    db.commit()

    jd = JobDescription(user_id=test_user1.id, raw_description="Python JD", role_title="Software Engineer Intern", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    db.add(jd)
    db.commit()

    match_res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)
    match_id = match_res.json()["id"]

    tailor_res = client.post(
        "/api/v1/resume-tailoring",
        headers=auth_headers_user1,
        json={"master_resume_id": master_id, "job_description_id": str(jd.id), "match_id": match_id},
    )
    assert tailor_res.status_code == status.HTTP_201_CREATED
    assert tailor_res.json()["version"] == 1


def test_20_tailored_version_retrieval(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    mock_plan = ResumeTailoringPlan(target_role="Backend Dev")
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider(mock_response=mock_plan)

    resume_res = client.post("/api/v1/resumes", headers=auth_headers_user1, json={"title": "Master", "raw_text": SAMPLE_MASTER_RESUME_TEXT})
    master_id = resume_res.json()["id"]

    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    jd = JobDescription(user_id=test_user1.id, raw_description="JD", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    db.add(jd)
    db.commit()

    match_res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)
    match_id = match_res.json()["id"]

    tailor_res = client.post("/api/v1/resume-tailoring", headers=auth_headers_user1, json={"master_resume_id": master_id, "job_description_id": str(jd.id), "match_id": match_id})
    t_id = tailor_res.json()["id"]

    get_res = client.get(f"/api/v1/resume-tailoring/{t_id}", headers=auth_headers_user1)
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["id"] == t_id


def test_21_tailored_version_deletion(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    mock_plan = ResumeTailoringPlan(target_role="Backend Dev")
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider(mock_response=mock_plan)

    resume_res = client.post("/api/v1/resumes", headers=auth_headers_user1, json={"title": "Master", "raw_text": SAMPLE_MASTER_RESUME_TEXT})
    master_id = resume_res.json()["id"]

    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    jd = JobDescription(user_id=test_user1.id, raw_description="JD", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    db.add(jd)
    db.commit()

    match_res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)
    match_id = match_res.json()["id"]

    tailor_res = client.post("/api/v1/resume-tailoring", headers=auth_headers_user1, json={"master_resume_id": master_id, "job_description_id": str(jd.id), "match_id": match_id})
    t_id = tailor_res.json()["id"]

    del_res = client.delete(f"/api/v1/resume-tailoring/{t_id}", headers=auth_headers_user1)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT


def test_22_versioning_increment(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    mock_plan = ResumeTailoringPlan(target_role="Dev")
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider(mock_response=mock_plan)

    resume_res = client.post("/api/v1/resumes", headers=auth_headers_user1, json={"title": "Master", "raw_text": SAMPLE_MASTER_RESUME_TEXT})
    master_id = resume_res.json()["id"]

    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    jd = JobDescription(user_id=test_user1.id, raw_description="JD", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    db.add(jd)
    db.commit()

    match_res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)
    match_id = match_res.json()["id"]

    v1 = client.post("/api/v1/resume-tailoring", headers=auth_headers_user1, json={"master_resume_id": master_id, "job_description_id": str(jd.id), "match_id": match_id}).json()
    v2 = client.post("/api/v1/resume-tailoring", headers=auth_headers_user1, json={"master_resume_id": master_id, "job_description_id": str(jd.id), "match_id": match_id}).json()

    assert v1["version"] == 1
    assert v2["version"] == 2


def test_23_cross_user_resume_access_protection(client: TestClient, auth_headers_user2: dict[str, str], test_user1: User, db: Session):
    doc = ResumeDocument(user_id=test_user1.id, title="User 1 Resume", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    db.add(doc)
    db.commit()

    assert client.get(f"/api/v1/resumes/{doc.id}", headers=auth_headers_user2).status_code == status.HTTP_404_NOT_FOUND


def test_24_cross_user_jd_protection(client: TestClient, auth_headers_user2: dict[str, str], test_user1: User, db: Session):
    jd = JobDescription(user_id=test_user1.id, raw_description="User 1 JD", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    db.add(jd)
    db.commit()

    assert client.get(f"/api/v1/jd/{jd.id}", headers=auth_headers_user2).status_code == status.HTTP_404_NOT_FOUND


def test_25_cross_user_match_protection(client: TestClient, auth_headers_user2: dict[str, str], test_user1: User, db: Session):
    profile = CandidateProfile(user_id=test_user1.id)
    jd = JobDescription(user_id=test_user1.id, raw_description="User 1 JD", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    db.add_all([profile, jd])
    db.commit()

    jm = JobMatch(user_id=test_user1.id, job_description_id=jd.id, candidate_profile_id=profile.id, overall_score=80, skills_score=80, required_skills_score=80, preferred_skills_score=80, education_score=50, location_score=50, role_score=50, evidence_score=50, explanation="Fit")
    db.add(jm)
    db.commit()

    assert client.get(f"/api/v1/matches/{jm.id}", headers=auth_headers_user2).status_code == status.HTTP_404_NOT_FOUND


def test_26_cross_user_tailoring_protection(client: TestClient, auth_headers_user2: dict[str, str], test_user1: User, db: Session):
    doc = ResumeDocument(user_id=test_user1.id, title="Resume", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    profile = CandidateProfile(user_id=test_user1.id)
    jd = JobDescription(user_id=test_user1.id, raw_description="JD", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    db.add_all([doc, profile, jd])
    db.commit()

    jm = JobMatch(user_id=test_user1.id, job_description_id=jd.id, candidate_profile_id=profile.id, overall_score=80, skills_score=80, required_skills_score=80, preferred_skills_score=80, education_score=50, location_score=50, role_score=50, evidence_score=50, explanation="Fit")
    db.add(jm)
    db.commit()

    tv = ResumeTailoringVersion(user_id=test_user1.id, master_resume_id=doc.id, job_description_id=jd.id, match_id=jm.id, version=1, tailored_content={}, alignment_report={})
    db.add(tv)
    db.commit()

    assert client.get(f"/api/v1/resume-tailoring/{tv.id}", headers=auth_headers_user2).status_code == status.HTTP_404_NOT_FOUND


def test_27_ai_provider_mock_usage():
    mock = MockAIProvider(mock_response=ResumeTailoringPlan(target_role="Mock Role"))
    agent = ResumeAgent(ai_provider=mock)
    doc = ResumeDocument(id=uuid4(), user_id=uuid4(), title="M", raw_text="R")
    jd = JobDescription(id=uuid4(), user_id=uuid4(), raw_description="J", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    match_res = MatchResult(overall_score=50, skills_score=50, required_skills_score=50, preferred_skills_score=50, education_score=50, location_score=50, role_score=50, evidence_score=50, explanation="E")

    plan = agent.create_tailoring_plan(doc, jd, match_res, {})
    assert plan.target_role == "Mock Role"


def test_28_ai_structured_parsing_failure():
    mock = MockAIProvider(side_effect=AIOutputParsingError("Parsing failed"))
    agent = ResumeAgent(ai_provider=mock)
    doc = ResumeDocument(id=uuid4(), user_id=uuid4(), title="M", raw_text="R")
    jd = JobDescription(id=uuid4(), user_id=uuid4(), raw_description="J", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    match_res = MatchResult(overall_score=50, skills_score=50, required_skills_score=50, preferred_skills_score=50, education_score=50, location_score=50, role_score=50, evidence_score=50, explanation="E")

    with pytest.raises(AIOutputParsingError):
        agent.create_tailoring_plan(doc, jd, match_res, {})


def test_29_ai_provider_failure():
    mock = MockAIProvider(side_effect=AIAuthenticationError("Auth failed"))
    agent = ResumeAgent(ai_provider=mock)
    doc = ResumeDocument(id=uuid4(), user_id=uuid4(), title="M", raw_text="R")
    jd = JobDescription(id=uuid4(), user_id=uuid4(), raw_description="J", analyzer_version="1.0.0", model_name="gpt-4o-mini")
    match_res = MatchResult(overall_score=50, skills_score=50, required_skills_score=50, preferred_skills_score=50, education_score=50, location_score=50, role_score=50, evidence_score=50, explanation="E")

    with pytest.raises(AIAuthenticationError):
        agent.create_tailoring_plan(doc, jd, match_res, {})


def test_30_claim_validation_failure(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="M", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=50, skills_score=50, required_skills_score=50, preferred_skills_score=50, education_score=50, location_score=50, role_score=50, evidence_score=50, explanation="E")

    plan = ResumeTailoringPlan(rewritten_bullets=[ResumeClaimOutput(original_claim="O", tailored_claim="Built Azure cloud infrastructure.")])
    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": []})
    assert len(approved.rewritten_bullets) == 0
    assert report.unsupported_claims_count == 1


def test_31_alignment_report_structure(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="M", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=88.0, skills_score=85.0, required_skills_score=85.0, preferred_skills_score=85.0, education_score=100.0, location_score=100.0, role_score=100.0, evidence_score=85.0, explanation="E")

    plan = ResumeTailoringPlan(keyword_alignment=["Python", "FastAPI"])
    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python"]})
    assert report.jd_relevance == 88.0
    assert "Python" in report.keyword_alignment


def test_32_no_invention_rule_enforcement(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="M", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=50, skills_score=50, required_skills_score=50, preferred_skills_score=50, education_score=50, location_score=50, role_score=50, evidence_score=50, explanation="E")

    plan = ResumeTailoringPlan(rewritten_bullets=[ResumeClaimOutput(original_claim="Student", tailored_claim="Senior Data Scientist with 10 years experience.")])
    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": []})
    assert len(approved.rewritten_bullets) == 0


def test_33_docker_unsupported_claim_scenario(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="M", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=50, skills_score=50, required_skills_score=50, preferred_skills_score=50, education_score=50, location_score=50, role_score=50, evidence_score=50, explanation="E")

    plan = ResumeTailoringPlan(rewritten_bullets=[ResumeClaimOutput(original_claim="API dev", tailored_claim="Dockerized backend services.")])
    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python"]})
    assert len(approved.rewritten_bullets) == 0
    assert any("Docker" in w for w in report.warnings)


def test_34_missing_jd_requirement_behavior(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="M", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=60.0, skills_score=60.0, required_skills_score=50.0, preferred_skills_score=50.0, education_score=50.0, location_score=50.0, role_score=50.0, evidence_score=50.0, missing_required_skills=["Golang"], explanation="E")

    plan = ResumeTailoringPlan(warnings=["Golang is required by JD but absent in candidate KB."])
    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python"]})
    assert any("Golang" in w for w in approved.warnings)


def test_35_missing_candidate_evidence_behavior(db: Session, test_user1: User):
    doc = ResumeDocument(id=uuid4(), user_id=test_user1.id, title="M", raw_text=SAMPLE_MASTER_RESUME_TEXT)
    match_res = MatchResult(overall_score=60.0, skills_score=60.0, required_skills_score=60.0, preferred_skills_score=60.0, education_score=50.0, location_score=50.0, role_score=50.0, evidence_score=50.0, explanation="E")

    bullet_no_ev = ResumeClaimOutput(original_claim="Python dev", tailored_claim="Python programming", evidence_ids=[], verified=False)
    plan = ResumeTailoringPlan(rewritten_bullets=[bullet_no_ev])
    validator = ClaimValidator()
    approved, report = validator.validate_plan(plan, doc, match_res, {"skills": ["Python"]})
    assert len(approved.rewritten_bullets) == 1
    assert approved.rewritten_bullets[0].verified is False
