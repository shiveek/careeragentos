"""Regression tests for defects discovered during the CareerAgentOS QA audit."""
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.candidate import CandidateProfile
from app.models.job_description import JobDescription
from app.models.job_discovery import JobListing, JobSource
from app.models.job_match import JobMatch
from app.models.resume import ResumeDocument, ResumeTailoringVersion
from app.models.user import User
from app.services.application_answers import ApplicationAnswerService
from app.services.job_sources.base import is_safe_external_url
from app.services.pdf_renderer import PDFRenderer
from app.services.skill_matching import skills_match
from app.services.storage import LocalArtifactStorage, S3ArtifactStorage, get_storage


def test_storage_blocks_path_traversal():
    with tempfile.TemporaryDirectory() as tmpdir:
        storage = LocalArtifactStorage(base_dir=tmpdir)
        with pytest.raises(ValueError):
            storage._full_path("../../etc/passwd")
        with pytest.raises(ValueError):
            storage._full_path("../escape.pdf")
        with pytest.raises(ValueError):
            storage._full_path("/etc/passwd")
        safe_path = storage._full_path("user123/resume.pdf")
        assert Path(safe_path).resolve().is_relative_to(Path(tmpdir).resolve())


def test_storage_respects_s3_env_aliases():
    with patch("app.services.storage.settings") as mock_settings:
        mock_settings.storage_provider = "s3"
        mock_settings.s3_endpoint_url = "https://s3.example.com"
        mock_settings.s3_bucket_name = "custom-bucket"
        mock_settings.s3_access_key_id = "test-access"
        mock_settings.s3_secret_access_key = "test-secret"
        mock_settings.s3_region_name = "eu-west-1"

        storage = get_storage()
        assert isinstance(storage, S3ArtifactStorage)
        assert storage.bucket == "custom-bucket"
        assert storage.endpoint_url == "https://s3.example.com"
        assert storage.access_key == "test-access"
        assert storage.region == "eu-west-1"


def test_job_schedule_blocks_cross_user_source_id(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    auth_headers_user2: dict[str, str],
):
    src_resp = client.post(
        "/api/v1/job-sources",
        headers=auth_headers_user1,
        json={
            "name": "User 1 Private Source",
            "source_type": "GENERIC_JSON",
            "base_url": "https://example.com/jobs.json",
            "enabled": True,
        },
    )
    assert src_resp.status_code == 201
    source_id = src_resp.json()["id"]

    sched_resp = client.post(
        "/api/v1/job-schedules",
        headers=auth_headers_user2,
        json={
            "source_id": source_id,
            "schedule_type": "INTERVAL",
            "interval_hours": 6,
            "enabled": True,
        },
    )
    assert sched_resp.status_code == 404


def test_ssrf_url_validation():
    assert is_safe_external_url("http://127.0.0.1:8000/health") is False
    assert is_safe_external_url("http://localhost:6379") is False
    assert is_safe_external_url("http://169.254.169.254/latest/meta-data/") is False
    assert is_safe_external_url("http://10.0.0.5/internal") is False
    assert is_safe_external_url("http://192.168.1.1/admin") is False
    assert is_safe_external_url("file:///etc/passwd") is False
    assert is_safe_external_url("javascript:alert(1)") is False
    with patch("app.services.job_sources.base.socket.getaddrinfo") as mock_dns:
        mock_dns.return_value = [(2, 1, 6, "", ("93.184.216.34", 0))]
        assert is_safe_external_url("https://example.com/jobs.json") is True


def test_skill_matching_word_boundaries():
    assert skills_match("C", "CSS") is False
    assert skills_match("C", "Docker") is False
    assert skills_match("R", "React") is False
    assert skills_match("Go", "Django") is False
    assert skills_match("Go", "MongoDB") is False
    assert skills_match("SQL", "NoSQL") is False
    assert skills_match("Python", "py") is True
    assert skills_match("PostgreSQL", "Postgres") is True
    assert skills_match("Kubernetes", "k8s") is True
    assert skills_match("Python", "Python programming") is True


def test_pdf_no_fabricated_education_and_ascii_filename(test_user1: User):
    tailoring = ResumeTailoringVersion(
        user_id=test_user1.id,
        user=test_user1,
        master_resume_id=test_user1.id,
        job_description_id=test_user1.id,
        match_id=test_user1.id,
        target_role="Backend Engineer",
        tailored_content={"rewritten_summary": "Summary"},
    )
    render_data = PDFRenderer.transform_tailoring_to_render_data(tailoring, None, None)
    assert render_data.education == []
    assert render_data.name == test_user1.full_name

    filename = PDFRenderer.sanitize_filename("José García", "ML Engineer — NLP")
    assert filename.isascii()
    assert filename == "Jose_Garcia_ML_Engineer_NLP.pdf"


def test_ats_classic_template_path_and_utf8_package():
    repo_root = Path(__file__).resolve().parents[2]
    tpl_path = repo_root / "resume-engine" / "templates" / "ats_classic" / "resume.tex"
    assert tpl_path.exists()
    content = tpl_path.read_text(encoding="utf-8")
    assert r"\usepackage[utf8]{utf8}" not in content
    assert r"\usepackage[utf8]{inputenc}" in content
    assert r"\usepackage[T1]{fontenc}" in content


def test_application_answers_use_real_user_identity_without_fabrication(db: Session, test_user1: User):
    profile = CandidateProfile(user_id=test_user1.id, headline="Backend Engineer", summary="Python developer")
    db.add(profile)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Backend Engineer role",
        analyzer_version="1.0.0",
        model_name="test",
    )
    db.add(jd)
    db.commit()

    match = JobMatch(
        user_id=test_user1.id,
        job_description_id=jd.id,
        candidate_profile_id=profile.id,
        overall_score=70.0,
        skills_score=70.0,
        required_skills_score=70.0,
        preferred_skills_score=70.0,
        education_score=70.0,
        location_score=70.0,
        role_score=70.0,
        evidence_score=70.0,
        explanation="Test",
    )
    db.add(match)
    db.commit()

    master = ResumeDocument(user_id=test_user1.id, title="Master", raw_text="Python dev")
    db.add(master)
    db.commit()

    tailoring = ResumeTailoringVersion(
        user_id=test_user1.id,
        master_resume_id=master.id,
        job_description_id=jd.id,
        match_id=match.id,
        target_role="Backend Engineer",
        tailored_content={},
        alignment_report={},
    )
    db.add(tailoring)
    db.commit()

    app_obj = Application(
        user_id=test_user1.id,
        job_description_id=jd.id,
        match_id=match.id,
        tailoring_version_id=tailoring.id,
        status="READY_FOR_USER_APPROVAL",
    )
    db.add(app_obj)
    db.commit()

    answers = ApplicationAnswerService.generate_answers_for_application(
        db,
        test_user1.id,
        app_obj,
        ["Full Name", "Email Address", "Phone Number", "Location"],
    )
    by_q = {a.question: a for a in answers}
    assert by_q["Full Name"].answer == test_user1.full_name
    assert by_q["Full Name"].verified is True
    assert by_q["Email Address"].answer == test_user1.email
    assert by_q["Email Address"].verified is True
    assert by_q["Phone Number"].verified is False
    assert by_q["Phone Number"].requires_review is True
    assert by_q["Location"].verified is False
    assert by_q["Location"].requires_review is True


def test_job_recommendations_populate_real_skills(
    db: Session,
    client: TestClient,
    auth_headers_user1: dict[str, str],
    test_user1: User,
):
    profile = CandidateProfile(user_id=test_user1.id, headline="Backend Dev")
    db.add(profile)
    db.commit()

    jd = JobDescription(
        user_id=test_user1.id,
        raw_description="Need Python and Docker",
        required_skills=["Python", "Docker"],
        analyzer_version="1.0.0",
        model_name="test",
    )
    db.add(jd)
    db.commit()

    match = JobMatch(
        user_id=test_user1.id,
        job_description_id=jd.id,
        candidate_profile_id=profile.id,
        overall_score=60.0,
        skills_score=50.0,
        required_skills_score=50.0,
        preferred_skills_score=100.0,
        education_score=50.0,
        location_score=50.0,
        role_score=50.0,
        evidence_score=50.0,
        matched_required_skills=[{"job_skill": "Python", "candidate_skill": "Python", "matched": True}],
        missing_required_skills=["Docker"],
        evidence_mapping=[{"skill": "Python", "evidence_status": "evidenced"}],
        explanation="Partial match",
    )
    db.add(match)
    db.commit()

    listing = JobListing(
        user_id=test_user1.id,
        company_name="Test Corp",
        title="Backend Engineer",
        description="Need Python and Docker",
        raw_text_hash="qa-rec-hash",
        job_description_id=jd.id,
    )
    db.add(listing)
    db.commit()

    resp = client.get("/api/v1/job-recommendations", headers=auth_headers_user1)
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["matched_skills"] == ["Python"]
    assert items[0]["missing_skills"] == ["Docker"]
    assert items[0]["evidence_supported_skills"] == ["Python"]


def test_database_url_normalization_for_render():
    from app.core.config import Settings

    assert (
        Settings.normalize_database_url("postgres://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        Settings.normalize_database_url("postgresql://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        Settings.normalize_database_url("postgresql+psycopg://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        Settings.normalize_database_url("sqlite:///:memory:")
        == "sqlite:///:memory:"
    )

