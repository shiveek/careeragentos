from uuid import UUID, uuid4
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session


from app.models.candidate import CandidateEvidence, CandidateProfile, CandidateProject, CandidateSkill
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.user import User
from app.services.match_engine import MatchEngine
from app.services.skill_matching import match_skill_sets, normalize_skill, skills_match


# ==========================================
# Unit Tests: Skill Matching & Normalization (1 - 11)
# ==========================================

def test_1_perfect_required_skill_match():
    jd_skills = ["Python", "FastAPI"]
    cand_skills = ["Python", "FastAPI"]
    matched, missing = match_skill_sets(jd_skills, cand_skills)
    assert len(matched) == 2
    assert len(missing) == 0


def test_2_partial_required_skill_match():
    jd_skills = ["Python", "FastAPI", "Docker"]
    cand_skills = ["Python"]
    matched, missing = match_skill_sets(jd_skills, cand_skills)
    assert len(matched) == 1
    assert "FastAPI" in missing
    assert "Docker" in missing


def test_3_missing_required_skill():
    jd_skills = ["Kubernetes"]
    cand_skills = ["Python", "FastAPI"]
    matched, missing = match_skill_sets(jd_skills, cand_skills)
    assert len(matched) == 0
    assert "Kubernetes" in missing


def test_4_preferred_skill_match():
    jd_skills = ["Docker"]
    cand_skills = ["Docker"]
    matched, missing = match_skill_sets(jd_skills, cand_skills)
    assert len(matched) == 1
    assert len(missing) == 0


def test_5_preferred_skill_gap():
    jd_skills = ["AWS", "GCP"]
    cand_skills = ["Azure"]
    matched, missing = match_skill_sets(jd_skills, cand_skills)
    assert len(matched) == 0
    assert "AWS" in missing
    assert "GCP" in missing


def test_6_empty_required_skills():
    matched, missing = match_skill_sets([], ["Python"])
    assert len(matched) == 0
    assert len(missing) == 0


def test_7_empty_preferred_skills():
    matched, missing = match_skill_sets([], ["FastAPI"])
    assert len(matched) == 0
    assert len(missing) == 0


def test_8_duplicate_jd_skills():
    jd_skills = ["Python", "python", "PYTHON"]
    cand_skills = ["Python"]
    matched, missing = match_skill_sets(jd_skills, cand_skills)
    assert len(matched) == 3


def test_9_case_normalization():
    assert normalize_skill("  rest api  ") == "REST API"
    assert normalize_skill("RESTful APIs") == "REST API"
    assert normalize_skill("postgres sql") == "PostgreSQL"
    assert normalize_skill("py") == "Python"
    assert normalize_skill("js") == "JavaScript"


def test_10_react_vs_react_native_separation():
    assert skills_match("React", "React Native") is False
    assert skills_match("React Native", "React") is False


def test_11_java_vs_javascript_separation():
    assert skills_match("Java", "JavaScript") is False
    assert skills_match("JavaScript", "Java") is False


# ==========================================
# Unit Tests: Evidence & Scoring (12 - 22)
# ==========================================

def test_12_evidence_mapping(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    db.commit()

    sk = CandidateSkill(candidate_profile_id=profile.id, skill_name="FastAPI")
    db.add(sk)
    proj = CandidateProject(
        candidate_profile_id=profile.id,
        name="AgentCart",
        description="FastAPI e-commerce project",
        technologies="FastAPI",
    )
    db.add(proj)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="FastAPI Dev",
        required_skills=["FastAPI"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    assert len(res.evidence_mapping) == 1
    assert res.evidence_mapping[0]["skill"] == "FastAPI"


def test_13_verified_evidence(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    db.commit()

    sk = CandidateSkill(candidate_profile_id=profile.id, skill_name="Python")
    db.add(sk)

    ev = CandidateEvidence(
        candidate_profile_id=profile.id,
        evidence_type="certificate",
        title="Python Certified",
        description="Verified Python test",
        verified=True,
    )
    db.add(ev)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Python Dev",
        required_skills=["Python"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    python_match = res.matched_required_skills[0]
    assert python_match.confidence == 1.0
    assert python_match.evidence_status == "evidenced"


def test_14_unverified_evidence(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    db.commit()

    sk = CandidateSkill(candidate_profile_id=profile.id, skill_name="Python")
    db.add(sk)

    ev = CandidateEvidence(
        candidate_profile_id=profile.id,
        evidence_type="blog",
        title="My Python Blog",
        description="Unverified blog link",
        verified=False,
    )
    db.add(ev)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Python Dev",
        required_skills=["Python"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    python_match = res.matched_required_skills[0]
    assert python_match.confidence == 0.8


def test_15_no_evidence(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    db.commit()

    sk = CandidateSkill(candidate_profile_id=profile.id, skill_name="Docker")
    db.add(sk)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Docker Dev",
        required_skills=["Docker"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    docker_match = res.matched_required_skills[0]
    assert docker_match.confidence == 0.5
    assert docker_match.evidence_status == "not_evidenced"


def test_16_education_aligned(db: Session, test_user1: User):
    profile = CandidateProfile(
        user_id=test_user1.id,
        summary="Bachelor of Science in Computer Science",
    )
    db.add(profile)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Degree required",
        education_requirements=["Bachelor's degree in Computer Science"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    assert res.education_status == "aligned"
    assert res.education_score == 100.0


def test_17_education_insufficient_data(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id, summary="Self taught dev")
    db.add(profile)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Master's degree required",
        education_requirements=["Master's degree in Artificial Intelligence"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    assert res.education_status == "insufficient_data"
    assert res.education_score == 50.0


def test_18_location_aligned(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id, location="Bangalore, India")
    db.add(profile)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Bangalore office position",
        location="Bangalore, India",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    assert res.location_status == "aligned"
    assert res.location_score == 100.0


def test_19_location_insufficient_data(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id, location="London, UK")
    db.add(profile)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="New York On-site",
        location="New York, USA",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    assert res.location_status == "insufficient_data"
    assert res.location_score == 50.0


def test_20_role_aligned(db: Session, test_user1: User):
    profile = CandidateProfile(
        user_id=test_user1.id,
        preferred_roles="Software Engineer Intern",
        headline="Aspiring Software Engineer",
    )
    db.add(profile)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Software Engineer Intern Needed",
        role_title="Software Engineer Intern",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    assert res.role_status == "aligned"
    assert res.role_score == 100.0


def test_21_role_insufficient_data(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Principal Systems Architect",
        role_title="Principal Systems Architect",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    assert res.role_status == "insufficient_data"
    assert res.role_score == 50.0


def test_22_overall_score_calculation(db: Session, test_user1: User):
    profile = CandidateProfile(
        user_id=test_user1.id,
        summary="Bachelor's degree in Computer Science",
        location="Remote",
        preferred_roles="Backend Developer",
    )
    db.add(profile)
    db.commit()

    sk = CandidateSkill(candidate_profile_id=profile.id, skill_name="Python")
    db.add(sk)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Backend Dev",
        role_title="Backend Developer",
        location="Remote",
        education_requirements=["CS Degree"],
        required_skills=["Python"],
        preferred_skills=["Docker"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    engine = MatchEngine()
    res = engine.match_job_to_candidate(db, jd, profile)
    assert 0.0 <= res.overall_score <= 100.0
    assert res.overall_score > 60.0


# ==========================================
# Integration Tests: Security & API (23 - 30)
# ==========================================

def test_23_cross_user_protection(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    auth_headers_user2: dict[str, str],
    test_user1: User,
    test_user2: User,
    db: Session,
):
    profile1 = CandidateProfile(user_id=test_user1.id)
    profile2 = CandidateProfile(user_id=test_user2.id)
    db.add_all([profile1, profile2])

    jd1 = JobDescription(
        user_id=test_user1.id,
        raw_description="User 1 Job",
        required_skills=["Python"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd1)
    db.commit()

    create_res = client.post(f"/api/v1/matches/{jd1.id}", headers=auth_headers_user1)
    match_id = create_res.json()["id"]

    assert client.post(f"/api/v1/matches/{jd1.id}", headers=auth_headers_user2).status_code == status.HTTP_404_NOT_FOUND
    assert client.get(f"/api/v1/matches/{match_id}", headers=auth_headers_user2).status_code == status.HTTP_404_NOT_FOUND


def test_24_unauthorized_access(client: TestClient):
    random_uuid = str(uuid4())
    assert client.post(f"/api/v1/matches/{random_uuid}").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get("/api/v1/matches").status_code == status.HTTP_401_UNAUTHORIZED


def test_25_job_description_ownership_protection(
    client: TestClient,
    auth_headers_user2: dict[str, str],
    test_user1: User,
    db: Session,
):
    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="User 1 Private JD",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user2)
    assert res.status_code == status.HTTP_404_NOT_FOUND


def test_26_candidate_profile_missing(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="No Candidate Profile Job",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)
    assert res.status_code == status.HTTP_404_NOT_FOUND
    assert "Candidate profile not found" in res.json()["detail"]


def test_27_match_persistence(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Persistent Match Job",
        required_skills=["Python"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)
    assert res.status_code == status.HTTP_201_CREATED
    match_id = res.json()["id"]

    stmt = select(JobMatch).where(JobMatch.id == UUID(match_id))
    assert db.scalar(stmt) is not None



def test_28_match_retrieval(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Retrieval Job",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    create_res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)
    match_id = create_res.json()["id"]

    get_res = client.get(f"/api/v1/matches/{match_id}", headers=auth_headers_user1)
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["id"] == match_id


def test_29_match_deletion(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Deletion Job",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    create_res = client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)
    match_id = create_res.json()["id"]

    del_res = client.delete(f"/api/v1/matches/{match_id}", headers=auth_headers_user1)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT

    assert client.get(f"/api/v1/matches/{match_id}", headers=auth_headers_user1).status_code == status.HTTP_404_NOT_FOUND


def test_30_match_refresh(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
    db: Session,
):
    profile = CandidateProfile(user_id=test_user1.id)
    db.add(profile)
    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Refresh Job",
        required_skills=["Python"],
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()

    client.post(f"/api/v1/matches/{jd.id}", headers=auth_headers_user1)

    # Add skill to candidate profile
    sk = CandidateSkill(candidate_profile_id=profile.id, skill_name="Python")
    db.add(sk)
    db.commit()

    refresh_res = client.post(f"/api/v1/matches/{jd.id}/refresh", headers=auth_headers_user1)
    assert refresh_res.status_code == status.HTTP_200_OK
    assert refresh_res.json()["required_skills_score"] == 100.0
