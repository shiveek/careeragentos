import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.api.jd import get_ai_provider
from app.main import app
from app.schemas.jd_analyzer import JDAnalysisResult
from app.services.ai_provider import (
    AIAuthenticationError,
    AIOutputParsingError,
    AITimeoutError,
    MockAIProvider,
)
from app.services.jd_analyzer import InvalidJDError, JDAnalyzer
from app.services.normalization import normalize_string, normalize_string_list


# ==========================================
# Unit Tests: Normalization & JDAnalyzer
# ==========================================

def test_normalization_casing_and_deduplication():
    raw_skills = ["Python", "python", "PYTHON", "FastAPI", "fastapi"]
    normalized = normalize_string_list(raw_skills)
    assert normalized == ["Python", "FastAPI"]


def test_normalization_distinct_tech_preservation():
    raw_tech = ["React", "React Native", "Java", "JavaScript"]
    normalized = normalize_string_list(raw_tech)
    assert "React" in normalized
    assert "React Native" in normalized
    assert "Java" in normalized
    assert "JavaScript" in normalized
    assert len(normalized) == 4


def test_normalization_punctuation_stripping():
    assert normalize_string("  Python,  ") == "Python"
    assert normalize_string(' "FastAPI" ') == "FastAPI"
    assert normalize_string(None) is None


def test_jd_analyzer_empty_and_whitespace_validation():
    analyzer = JDAnalyzer(ai_provider=MockAIProvider())
    with pytest.raises(InvalidJDError, match="cannot be empty"):
        analyzer.analyze("")

    with pytest.raises(InvalidJDError, match="cannot be empty"):
        analyzer.analyze("   \n\t  ")


def test_jd_analyzer_max_length_validation():
    analyzer = JDAnalyzer(ai_provider=MockAIProvider())
    long_text = "A" * 50001
    with pytest.raises(InvalidJDError, match="exceeds maximum allowed length"):
        analyzer.analyze(long_text)


def test_jd_analyzer_extraction_with_mock():
    mock_result = JDAnalysisResult(
        role_title="Software Engineer Intern",
        company_name="Tech Corp",
        location="Bangalore, India",
        employment_type="Internship",
        required_skills=["Python", "python", "SQL", "REST APIs"],
        preferred_skills=["FastAPI", "Docker"],
        responsibilities=["Build backend APIs", "Write unit tests"],
        qualifications=["Pursuing Bachelor's degree in CS"],
        keywords=["Python", "REST APIs", "SQL", "Git"],
    )
    mock_provider = MockAIProvider(mock_response=mock_result)
    analyzer = JDAnalyzer(ai_provider=mock_provider)

    res = analyzer.analyze("Sample JD text")
    assert res.role_title == "Software Engineer Intern"
    # Verify normalization deduplicated Python
    assert res.required_skills == ["Python", "SQL", "REST APIs"]
    assert res.preferred_skills == ["FastAPI", "Docker"]


def test_jd_analyzer_ai_exceptions():
    timeout_provider = MockAIProvider(side_effect=AITimeoutError("Timed out"))
    analyzer = JDAnalyzer(ai_provider=timeout_provider)
    with pytest.raises(AITimeoutError):
        analyzer.analyze("Valid job description")


# ==========================================
# Integration Tests: /api/v1/jd Endpoints
# ==========================================

TEST_PHASE_M_JD = """
Title:
Software Engineer Intern

Description:

"We are looking for a Software Engineer Intern to join our engineering team.

Responsibilities:
* Build and maintain backend APIs.
* Develop features using Python and FastAPI.
* Work with PostgreSQL databases.
* Write unit and integration tests.
* Collaborate with frontend engineers.

Required qualifications:
* Pursuing a Bachelor's degree in Computer Science or a related field.
* Strong Python programming skills.
* Knowledge of REST APIs and SQL.
* Familiarity with Git.

Preferred qualifications:
* Experience with FastAPI.
* Experience with Docker.
* Familiarity with cloud platforms.

Location:
Bangalore, India.

Employment type:
Internship."
"""


def test_analyze_endpoint_phase_m_test_jd(client: TestClient, auth_headers_user1: dict[str, str]):
    mock_result = JDAnalysisResult(
        role_title="Software Engineer Intern",
        company_name=None,
        location="Bangalore, India",
        employment_type="Internship",
        experience_level="Internship",
        required_skills=["Python", "REST APIs", "SQL", "Git"],
        preferred_skills=["FastAPI", "Docker", "Cloud platforms"],
        education_requirements=["Pursuing a Bachelor's degree in Computer Science or a related field"],
        responsibilities=[
            "Build and maintain backend APIs",
            "Develop features using Python and FastAPI",
            "Work with PostgreSQL databases",
            "Write unit and integration tests",
            "Collaborate with frontend engineers",
        ],
        qualifications=[
            "Pursuing a Bachelor's degree in Computer Science or a related field",
            "Strong Python programming skills",
            "Knowledge of REST APIs and SQL",
            "Familiarity with Git",
        ],
        keywords=["Python", "FastAPI", "PostgreSQL", "REST APIs", "SQL", "Git", "Docker"],
    )

    mock_provider = MockAIProvider(mock_response=mock_result)
    app.dependency_overrides[get_ai_provider] = lambda: mock_provider

    response = client.post(
        "/api/v1/jd/analyze",
        headers=auth_headers_user1,
        json={"description": TEST_PHASE_M_JD},
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["role_title"] == "Software Engineer Intern"
    assert data["location"] == "Bangalore, India"
    assert data["employment_type"] == "Internship"
    assert "Python" in data["required_skills"]
    assert "FastAPI" in data["preferred_skills"]
    assert data["analyzer_version"] == "1.0.0"
    assert data["analysis_status"] == "completed"


def test_analyze_endpoint_validation_errors(client: TestClient, auth_headers_user1: dict[str, str]):
    # Empty string (pydantic min_length error)
    res = client.post(
        "/api/v1/jd/analyze",
        headers=auth_headers_user1,
        json={"description": ""},
    )
    assert res.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # Whitespace string
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider()
    res = client.post(
        "/api/v1/jd/analyze",
        headers=auth_headers_user1,
        json={"description": "             "},
    )
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "cannot be empty" in res.json()["detail"]


def test_analyze_endpoint_ai_errors(client: TestClient, auth_headers_user1: dict[str, str]):
    # AI Auth Error
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider(
        side_effect=AIAuthenticationError("API key invalid")
    )
    res = client.post(
        "/api/v1/jd/analyze",
        headers=auth_headers_user1,
        json={"description": TEST_PHASE_M_JD},
    )
    assert res.status_code == status.HTTP_502_BAD_GATEWAY
    assert "authentication failed" in res.json()["detail"]

    # AI Timeout Error
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider(
        side_effect=AITimeoutError("Request timeout")
    )
    res = client.post(
        "/api/v1/jd/analyze",
        headers=auth_headers_user1,
        json={"description": TEST_PHASE_M_JD},
    )
    assert res.status_code == status.HTTP_503_SERVICE_UNAVAILABLE

    # AI Output Parsing Error
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider(
        side_effect=AIOutputParsingError("Failed schema")
    )
    res = client.post(
        "/api/v1/jd/analyze",
        headers=auth_headers_user1,
        json={"description": TEST_PHASE_M_JD},
    )
    assert res.status_code == status.HTTP_502_BAD_GATEWAY


def test_jd_crud_and_cross_user_protection(
    client: TestClient,
    auth_headers_user1: dict[str, str],
    auth_headers_user2: dict[str, str],
):
    mock_result = JDAnalysisResult(
        role_title="Backend Engineer",
        company_name="Acme Inc",
        location="Remote",
        required_skills=["Python", "FastAPI"],
    )
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider(mock_response=mock_result)

    # 1. Create analysis for User 1
    create_res = client.post(
        "/api/v1/jd/analyze",
        headers=auth_headers_user1,
        json={"description": "We need a Backend Engineer proficient in Python and FastAPI. Remote position."},
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    analysis_id = create_res.json()["id"]

    # 2. GET user 1 analyses list
    list_res = client.get("/api/v1/jd", headers=auth_headers_user1)
    assert list_res.status_code == status.HTTP_200_OK
    assert len(list_res.json()) == 1
    assert list_res.json()[0]["id"] == analysis_id

    # 3. GET single analysis for User 1
    get_res = client.get(f"/api/v1/jd/{analysis_id}", headers=auth_headers_user1)
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["role_title"] == "Backend Engineer"

    # 4. Cross-user isolation: User 2 attempts to GET User 1's analysis -> 404
    cross_get = client.get(f"/api/v1/jd/{analysis_id}", headers=auth_headers_user2)
    assert cross_get.status_code == status.HTTP_404_NOT_FOUND

    # 5. Cross-user isolation: User 2 attempts to DELETE User 1's analysis -> 404
    cross_del = client.delete(f"/api/v1/jd/{analysis_id}", headers=auth_headers_user2)
    assert cross_del.status_code == status.HTTP_404_NOT_FOUND

    # 6. DELETE analysis by User 1
    del_res = client.delete(f"/api/v1/jd/{analysis_id}", headers=auth_headers_user1)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT

    # 7. GET after delete -> 404
    get_after_del = client.get(f"/api/v1/jd/{analysis_id}", headers=auth_headers_user1)
    assert get_after_del.status_code == status.HTTP_404_NOT_FOUND


def test_unauthenticated_access(client: TestClient):
    res_post = client.post("/api/v1/jd/analyze", json={"description": "Some job description"})
    assert res_post.status_code == status.HTTP_401_UNAUTHORIZED

    res_get = client.get("/api/v1/jd")
    assert res_get.status_code == status.HTTP_401_UNAUTHORIZED
