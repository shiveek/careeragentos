import os
import shutil
import tempfile
from uuid import uuid4
import pytest

from app.models.candidate import CandidateProfile, CandidateSkill, CandidateProject
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.resume import ResumeDocument, ResumeSection, ResumeTailoringVersion
from app.models.resume_artifact import ResumeArtifact
from app.models.user import User
from app.schemas.pdf import ResumeRenderData
from app.services.latex_escape import escape_latex, escape_latex_url
from app.services.pdf_renderer import PDFRenderer, PDFLaTeXNotFoundError
from app.services.pdf_validator import PDFValidator, PDFValidationError


# --- 1. LaTeX Escaping Unit Tests ---

def test_latex_escaping_special_characters():
    raw_text = "C++ & Python % 100$ #1 _underscore_ {curly} ~tilde ^caret \\slash"
    escaped = escape_latex(raw_text)
    assert r"\&" in escaped
    assert r"\%" in escaped
    assert r"\$" in escaped
    assert r"\#" in escaped
    assert r"\_" in escaped
    assert r"\{" in escaped
    assert r"\}" in escaped
    assert r"\textasciitilde{}" in escaped
    assert r"\textasciicircum{}" in escaped
    assert r"\textbackslash{}" in escaped
    assert r"\textbackslash\{\}" not in escaped


def test_latex_escaping_single_backslash():
    assert escape_latex("\\") == r"\textbackslash{}"


def test_latex_escaping_all_special_characters_individually():
    special_cases = [
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
        ("\\", r"\textbackslash{}"),
    ]
    for raw, expected in special_cases:
        res = escape_latex(raw)
        assert res == expected, f"Failed for {raw}: expected {expected}, got {res}"


def test_latex_url_escaping():
    url = "https://example.com/test?param=1&user_id=123#section"
    escaped_url = escape_latex_url(url)
    assert r"\&" in escaped_url
    assert r"\_" in escaped_url
    assert r"\#" in escaped_url


# --- 2. Filename Sanitization Tests ---

def test_filename_sanitization():
    name = "Shiva Shankar / Admin"
    role = "Software Engineer (Intern)..."
    safe_name = PDFRenderer.sanitize_filename(name, role)
    assert safe_name == "Shiva_Shankar_Admin_Software_Engineer_Intern.pdf"
    assert "/" not in safe_name
    assert "\\" not in safe_name
    assert ".." not in safe_name


def test_filename_sanitization_fallback():
    safe_name = PDFRenderer.sanitize_filename("!!!", "???")
    assert safe_name == "Candidate_Resume.pdf"


# --- 3. DTO Transformation & Immutability Tests ---

def test_transform_tailoring_to_render_data():
    user = User(
        id=uuid4(),
        full_name="Shiva Shankar",
        email="shiva@example.com",
        hashed_password="pw",
    )
    tailoring_ver = ResumeTailoringVersion(
        id=uuid4(),
        user_id=user.id,
        user=user,
        master_resume_id=uuid4(),
        job_description_id=uuid4(),
        match_id=uuid4(),
        version=1,
        target_role="Backend Developer",
        tailoring_status="completed",
        tailored_content={
            "rewritten_summary": "Experienced Python Developer with FastAPI expertise.",
            "selected_skills": ["Python", "FastAPI", "PostgreSQL"],
            "rewritten_bullets": [
                {"tailored_claim": "Built high throughput REST APIs using FastAPI.", "accepted": True},
                {"tailored_claim": "Architected 100x scale Kubernetes cluster.", "accepted": False, "rejection_reason": "Unsupported"},
            ],
            "selected_experience": [
                {
                    "role": "Software Engineer",
                    "company": "Tech Corp",
                    "dates": "2022 - Present",
                    "bullets": ["Built high throughput REST APIs using FastAPI."],
                }
            ],
            "selected_projects": [
                {
                    "name": "CareerAgentOS",
                    "technologies": "Python, FastAPI, Redis",
                    "description": "AI agent platform",
                }
            ],
        },
        alignment_report={"jd_relevance": 90.0},
    )

    profile = CandidateProfile(
        user=user,
        location="San Francisco, CA",
    )

    render_data = PDFRenderer.transform_tailoring_to_render_data(tailoring_ver, profile)

    assert render_data.name == "Shiva Shankar"
    assert render_data.email == "shiva@example.com"
    assert render_data.summary == "Experienced Python Developer with FastAPI expertise."
    assert "Python" in render_data.skills
    assert len(render_data.experience) == 1
    assert render_data.experience[0]["role"] == "Software Engineer"
    # Ensure rejected claim was NOT included in render_data bullets
    for exp in render_data.experience:
        for bullet in exp.get("bullets", []):
            assert "Kubernetes" not in bullet


def test_master_resume_immutability_during_transform():
    master_resume = ResumeDocument(
        id=uuid4(),
        user_id=uuid4(),
        title="Master Resume Original",
        raw_text="ORIGINAL RAW MASTER TEXT",
    )
    section = ResumeSection(
        id=uuid4(),
        resume_document_id=master_resume.id,
        section_type="summary",
        section_order=1,
        content="Original master summary",
    )
    master_resume.sections = [section]

    tailoring_ver = ResumeTailoringVersion(
        id=uuid4(),
        user_id=uuid4(),
        master_resume_id=master_resume.id,
        job_description_id=uuid4(),
        match_id=uuid4(),
        version=1,
        target_role="Tailored Role",
        tailoring_status="completed",
        tailored_content={"rewritten_summary": "Tailored summary text"},
        alignment_report={},
    )

    render_data = PDFRenderer.transform_tailoring_to_render_data(tailoring_ver, master_resume=master_resume)

    # Verify master resume model object remains completely unchanged
    assert master_resume.raw_text == "ORIGINAL RAW MASTER TEXT"
    assert master_resume.sections[0].content == "Original master summary"
    assert render_data.summary == "Tailored summary text"


# --- 4. PDF Renderer Mock Mode & Validation Tests ---

def test_pdf_renderer_mock_mode(tmp_path):
    render_data = ResumeRenderData(
        name="Shiva Shankar",
        email="shiva@example.com",
        headline="Software Engineer",
        summary="Backend engineer skilled in Python and SQL.",
        skills=["Python", "FastAPI", "SQL"],
    )

    result = PDFRenderer.render_pdf(
        render_data=render_data,
        output_dir=str(tmp_path),
        mock_output=True,
    )

    assert result["status"] == "COMPLETED"
    assert os.path.exists(result["storage_path"])
    assert result["file_size"] > 100
    assert result["checksum"] is not None

    # Validate using PDFValidator
    val = PDFValidator.validate_pdf_file(
        pdf_path=result["storage_path"],
        expected_candidate_name="Shiva Shankar",
    )
    assert val["valid"] is True


def test_pdf_validator_file_too_small(tmp_path):
    tiny_pdf = tmp_path / "tiny.pdf"
    tiny_pdf.write_bytes(b"%PDF-1.4 tiny file")

    with pytest.raises(PDFValidationError, match="too small"):
        PDFValidator.validate_pdf_file(str(tiny_pdf))


def test_pdf_validator_invalid_header(tmp_path):
    invalid_pdf = tmp_path / "invalid.pdf"
    invalid_pdf.write_bytes(b"NOT_A_PDF_HEADER" + b"x" * 200)

    with pytest.raises(PDFValidationError, match="valid PDF magic bytes"):
        PDFValidator.validate_pdf_file(str(invalid_pdf))


def test_pdf_validator_missing_name(tmp_path):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"%PDF-1.4\nJohn Doe Resume Content" + b"x" * 200)

    with pytest.raises(PDFValidationError, match="Candidate first name 'shiva' not found"):
        PDFValidator.validate_pdf_file(str(pdf), expected_candidate_name="Shiva Shankar")


def test_pdf_validator_rejected_term_detected(tmp_path):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"%PDF-1.4\nShiva Shankar Resume\nBuilt Docker containers." + b"x" * 200)

    with pytest.raises(PDFValidationError, match=r"Rejected unsupported term 'docker'"):
        PDFValidator.validate_pdf_file(
            pdf_path=str(pdf),
            expected_candidate_name="Shiva Shankar",
            rejected_terms=["Docker"],
        )


def test_pdf_validator_rejected_term_case_insensitive_regression(tmp_path):
    pdf = tmp_path / "test_case.pdf"
    pdf.write_bytes(b"%PDF-1.4\nShiva Shankar Resume\nBuilt DOCKER containers." + b"x" * 200)

    with pytest.raises(PDFValidationError, match=r"Rejected unsupported term 'docker'"):
        PDFValidator.validate_pdf_file(
            pdf_path=str(pdf),
            expected_candidate_name="Shiva Shankar",
            rejected_terms=["docker"],
        )


# --- 5. Sample Data Shiva Shankar Rendering Verification ---

def test_sample_data_shiva_shankar_render(tmp_path):
    """
    Verifies full render flow for sample candidate Shiva Shankar:
    Emphasizes Python, SQL, FastAPI, AgentCart, Employee Attrition.
    Guarantees rejected Docker claim is completely excluded.
    """
    user = User(
        id=uuid4(),
        full_name="Shiva Shankar",
        email="shiva@example.com",
        hashed_password="pw",
    )
    tailoring_ver = ResumeTailoringVersion(
        id=uuid4(),
        user_id=user.id,
        user=user,
        master_resume_id=uuid4(),
        job_description_id=uuid4(),
        match_id=uuid4(),
        version=1,
        target_role="Software Engineer Intern",
        tailoring_status="completed",
        tailored_content={
            "rewritten_summary": "Computer Science student proficient in Python, FastAPI, and SQL.",
            "selected_skills": ["Python", "FastAPI", "SQL", "React", "Machine Learning", "Scikit-learn"],
            "rewritten_bullets": [
                {"tailored_claim": "Developed AgentCart using React, FastAPI, and PostgreSQL.", "accepted": True},
                {"tailored_claim": "Built Employee Attrition Prediction using Scikit-learn.", "accepted": True},
                {"tailored_claim": "Deployed microservices using Docker containers.", "accepted": False, "rejection_reason": "Unsupported technology 'docker'"},
            ],
            "selected_projects": [
                {"name": "AgentCart", "technologies": "React, FastAPI, PostgreSQL", "description": "E-commerce platform"},
                {"name": "Employee Attrition Prediction", "technologies": "Python, Scikit-learn", "description": "ML pipeline"},
            ],
        },
        alignment_report={"jd_relevance": 95.0},
    )

    profile = CandidateProfile(
        user=user,
    )

    render_data = PDFRenderer.transform_tailoring_to_render_data(tailoring_ver, profile)
    
    # 1. Verify render_data
    assert "Python" in render_data.skills
    assert "FastAPI" in render_data.skills
    assert "Docker" not in render_data.skills

    # 2. Render PDF
    result = PDFRenderer.render_pdf(render_data, str(tmp_path), mock_output=True)

    # 3. Validate absence of Docker in PDF
    val = PDFValidator.validate_pdf_file(
        pdf_path=result["storage_path"],
        expected_candidate_name="Shiva Shankar",
        rejected_terms=["Docker"],
    )
    assert val["valid"] is True


# --- 6. API Endpoint Integration Tests ---

def test_api_render_pdf_flow(client, auth_headers, test_user, db):
    # Setup prerequisite candidate, master resume, JD, match, and tailoring version
    profile = CandidateProfile(user_id=test_user.id)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    
    master_resume = ResumeDocument(user_id=test_user.id, title="Master Resume", raw_text="Master resume raw content text")
    db.add(master_resume)
    db.commit()
    db.refresh(master_resume)

    jd = JobDescription(
        user_id=test_user.id,
        company_name="Acme",
        role_title="Python Developer",
        raw_description="Job text requirement",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add(jd)
    db.commit()
    db.refresh(jd)

    match = JobMatch(
        user_id=test_user.id,
        job_description_id=jd.id,
        candidate_profile_id=profile.id,
        overall_score=85.0,
        skills_score=85.0,
        required_skills_score=85.0,
        preferred_skills_score=85.0,
        education_score=85.0,
        location_score=85.0,
        role_score=85.0,
        evidence_score=85.0,
        explanation="Test match explanation",
    )
    db.add(match)
    db.commit()
    db.refresh(match)

    tailoring = ResumeTailoringVersion(
        user_id=test_user.id,
        master_resume_id=master_resume.id,
        job_description_id=jd.id,
        match_id=match.id,
        version=1,
        target_role="Python Developer",
        tailoring_status="completed",
        tailored_content={"rewritten_summary": "Tailored Python developer summary"},
        alignment_report={"jd_relevance": 85.0},
    )
    db.add(tailoring)
    db.commit()
    db.refresh(tailoring)

    # 1. Post Render PDF
    response = client.post(f"/api/v1/resume-artifacts/render/{tailoring.id}", headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["file_type"] == "pdf"
    assert data["status"] == "COMPLETED"
    assert "download_url" in data
    artifact_id = data["id"]

    # 2. List Artifacts
    list_res = client.get("/api/v1/resume-artifacts", headers=auth_headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # 3. Get Metadata
    get_res = client.get(f"/api/v1/resume-artifacts/{artifact_id}", headers=auth_headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == artifact_id

    # 4. Download PDF
    dl_res = client.get(f"/api/v1/resume-artifacts/{artifact_id}/download", headers=auth_headers)
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/pdf"
    assert len(dl_res.content) > 100

    # 5. Delete Artifact
    del_res = client.delete(f"/api/v1/resume-artifacts/{artifact_id}", headers=auth_headers)
    assert del_res.status_code == 204


def test_api_render_pdf_cross_user_isolation(client, auth_headers, auth_headers_user2, test_user, test_user_2, db):
    profile = CandidateProfile(user_id=test_user.id)
    master_resume = ResumeDocument(user_id=test_user.id, title="User 1 Resume", raw_text="User 1 text")
    jd = JobDescription(
        user_id=test_user.id,
        company_name="Acme",
        role_title="Developer",
        raw_description="JD text",
        analyzer_version="1.0.0",
        model_name="gpt-4o-mini",
    )
    db.add_all([profile, master_resume, jd])
    db.commit()

    match = JobMatch(
        user_id=test_user.id,
        job_description_id=jd.id,
        candidate_profile_id=profile.id,
        overall_score=80.0,
        skills_score=80.0,
        required_skills_score=80.0,
        preferred_skills_score=80.0,
        education_score=80.0,
        location_score=80.0,
        role_score=80.0,
        evidence_score=80.0,
        explanation="Test match explanation",
    )
    db.add(match)
    db.commit()

    tailoring = ResumeTailoringVersion(
        user_id=test_user.id,
        master_resume_id=master_resume.id,
        job_description_id=jd.id,
        match_id=match.id,
        version=1,
        tailoring_status="completed",
        tailored_content={"rewritten_summary": "User 1 summary"},
        alignment_report={},
    )
    db.add(tailoring)
    db.commit()

    # User 2 tries to render User 1's tailoring version -> 404 Not Found
    res = client.post(f"/api/v1/resume-artifacts/render/{tailoring.id}", headers=auth_headers_user2)
    assert res.status_code == 404


def test_api_artifact_cross_user_access(client, auth_headers, auth_headers_user2, test_user, db):
    tailoring = ResumeTailoringVersion(
        user_id=test_user.id,
        master_resume_id=uuid4(),
        job_description_id=uuid4(),
        match_id=uuid4(),
        version=1,
        tailoring_status="completed",
        tailored_content={},
        alignment_report={},
    )
    db.add(tailoring)
    db.commit()

    artifact = ResumeArtifact(
        user_id=test_user.id,
        tailoring_version_id=tailoring.id,
        file_name="User1_Resume.pdf",
        storage_path="/tmp/user1.pdf",
        file_size=500,
        checksum="abc",
    )
    db.add(artifact)
    db.commit()

    # User 2 attempts to view User 1's artifact
    get_res = client.get(f"/api/v1/resume-artifacts/{artifact.id}", headers=auth_headers_user2)
    assert get_res.status_code == 404

    # User 2 attempts to download User 1's artifact
    dl_res = client.get(f"/api/v1/resume-artifacts/{artifact.id}/download", headers=auth_headers_user2)
    assert dl_res.status_code == 404

    # User 2 attempts to delete User 1's artifact
    del_res = client.delete(f"/api/v1/resume-artifacts/{artifact.id}", headers=auth_headers_user2)
    assert del_res.status_code == 404


# --- 7. Optional Real System pdflatex Compilation Test ---

@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="pdflatex command line tool is not installed on system")
def test_real_pdflatex_compilation_integration(tmp_path):
    render_data = ResumeRenderData(
        name="Shiva Shankar",
        email="shiva@example.com",
        phone="+1 555-0199",
        location="San Francisco, CA",
        headline="Software Engineer Intern",
        summary="Computer Science student proficient in Python and SQL.",
        skills=["Python", "FastAPI", "SQL", "PostgreSQL"],
        experience=[
            {
                "role": "Software Engineer Intern",
                "company": "Acme Corp",
                "dates": "2023 - Present",
                "location": "San Francisco, CA",
                "bullets": ["Developed REST APIs with FastAPI and PostgreSQL.", "Optimized SQL queries by 30%."],
            }
        ],
        education=[
            {"institution": "State University", "degree": "B.S. Computer Science", "dates": "2020 - 2024"}
        ],
    )

    result = PDFRenderer.render_pdf(
        render_data=render_data,
        output_dir=str(tmp_path),
        template_name="ats_classic",
        mock_output=False,
    )

    assert result["status"] == "COMPLETED"
    assert os.path.exists(result["storage_path"])
    assert result["file_size"] > 1000

    # Validate generated PDF using pypdf
    val = PDFValidator.validate_pdf_file(
        pdf_path=result["storage_path"],
        expected_candidate_name="Shiva Shankar",
    )
    assert val["valid"] is True
