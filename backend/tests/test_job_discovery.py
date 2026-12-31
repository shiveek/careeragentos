import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.job_discovery import JobSource, JobListing, JobSearchProfile, JobApplicationPolicy
from app.services.job_sources.registry import ConnectorRegistry
from app.schemas.job_discovery import NormalizedJob
from app.services.job_deduplication import JobDeduplicationEngine
from app.services.job_ranking import JobRankingService
from app.services.job_eligibility import JobEligibilityService
from app.models.user import User


@pytest.mark.asyncio
async def test_ashby_connector_parsing():
    connector = ConnectorRegistry.get_connector("ASHBY")
    config = {"board_name": "example"}
    jobs = await connector.discover_jobs(config, base_url="https://api.ashbyhq.com/posting-api/job-board/example")
    assert isinstance(jobs, list)


@pytest.mark.asyncio
async def test_lever_connector_parsing():
    connector = ConnectorRegistry.get_connector("LEVER")
    config = {"company_slug": "example"}
    jobs = await connector.discover_jobs(config, base_url="https://api.lever.co/v0/postings/example?mode=json")
    assert isinstance(jobs, list)


@pytest.mark.asyncio
async def test_greenhouse_connector_parsing():
    connector = ConnectorRegistry.get_connector("GREENHOUSE")
    config = {"board_token": "example"}
    jobs = await connector.discover_jobs(config, base_url="https://boards-api.greenhouse.io/v1/boards/example/jobs?content=true")
    assert isinstance(jobs, list)


@pytest.mark.asyncio
async def test_rss_connector_parsing():
    connector = ConnectorRegistry.get_connector("RSS")
    config = {"feed_url": "https://example.com/feed.xml"}
    jobs = await connector.discover_jobs(config)
    assert isinstance(jobs, list)


@pytest.mark.asyncio
async def test_generic_json_connector_parsing():
    connector = ConnectorRegistry.get_connector("GENERIC_JSON")
    config = {"endpoint_url": "https://example.com/api/jobs"}
    jobs = await connector.discover_jobs(config)
    assert isinstance(jobs, list)


def test_job_deduplication_engine(db: Session, test_user1: User):
    job1 = NormalizedJob(
        source_type="ASHBY",
        external_id="job-101",
        company_name="Cloud Corp",
        title="Senior Systems Engineer",
        description="Systems automation and cloud infrastructure.",
        location="Remote",
    )

    # First insertion
    listing1 = JobListing(
        user_id=test_user1.id,
        external_id=job1.external_id,
        company_name=job1.company_name,
        title=job1.title,
        description=job1.description,
        location=job1.location,
        raw_text_hash=JobDeduplicationEngine.compute_content_hash(job1.company_name, job1.title, job1.location, job1.description),
    )
    db.add(listing1)
    db.commit()

    # Second check should find existing listing
    found = JobDeduplicationEngine.find_existing_listing(db, test_user1.id, job1)
    assert found is not None
    assert found.id == listing1.id


def test_job_ranking_service(db: Session, test_user1: User):
    listing = JobListing(
        user_id=test_user1.id,
        company_name="Acme AI",
        title="Senior Python Backend Developer",
        description="Python FastAPI PostgreSQL Redis docker architecture.",
        location="Remote",
        raw_text_hash="dummyhash",
    )
    db.add(listing)
    db.commit()

    profile = JobSearchProfile(
        user_id=test_user1.id,
        target_roles=["Python Developer", "Backend Developer"],
        target_locations=["Remote"],
        preferred_keywords=["FastAPI", "PostgreSQL"],
    )

    score, reasons = JobRankingService.rank_listing(listing, None, profile)
    assert score > 50.0
    assert len(reasons) > 0


def test_job_eligibility_service(db: Session, test_user1: User):
    listing = JobListing(
        user_id=test_user1.id,
        company_name="Blocked Corp",
        title="Software Engineer",
        description="Standard engineering role.",
        raw_text_hash="dummyhash2",
    )
    db.add(listing)
    db.commit()

    policy = JobApplicationPolicy(
        user_id=test_user1.id,
        minimum_match_score=75.0,
        blocked_companies=["Blocked Corp"],
    )

    eligible, reasons, human_req = JobEligibilityService.evaluate_eligibility(listing, None, policy, None)
    assert eligible is False
    assert any("COMPANY_BLOCKED" in r for r in reasons)


def test_job_source_crud_and_sync_api(client: TestClient, auth_headers: dict[str, str]):
    # 1. Create source
    payload = {
        "name": "Acme Ashby Board",
        "source_type": "ASHBY",
        "base_url": "https://api.ashbyhq.com/posting-api/job-board/example",
        "configuration_json": {"board_name": "example"},
        "enabled": True,
    }
    resp1 = client.post("/api/v1/job-sources", json=payload, headers=auth_headers)
    assert resp1.status_code == 201
    source = resp1.json()
    assert source["name"] == "Acme Ashby Board"

    # 2. List sources
    resp2 = client.get("/api/v1/job-sources", headers=auth_headers)
    assert resp2.status_code == 200
    assert len(resp2.json()) >= 1

    # 3. Sync source
    source_id = source["id"]
    resp3 = client.post(f"/api/v1/job-sources/{source_id}/sync", headers=auth_headers)
    assert resp3.status_code == 200
    assert resp3.json()["status"] == "COMPLETED"


def test_job_search_profile_and_policy_api(client: TestClient, auth_headers: dict[str, str]):
    # 1. Put search profile
    prof_payload = {
        "target_roles": ["Lead Engineer", "Staff Backend Architect"],
        "target_locations": ["Bengaluru", "Remote"],
        "minimum_match_score": 80.0,
        "required_keywords": ["Python"],
        "preferred_keywords": ["FastAPI", "PostgreSQL"],
    }
    resp1 = client.put("/api/v1/job-search-profiles", json=prof_payload, headers=auth_headers)
    assert resp1.status_code == 200
    assert resp1.json()["minimum_match_score"] == 80.0

    # 2. Put application policy
    pol_payload = {
        "minimum_match_score": 85.0,
        "auto_prepare_enabled": True,
        "require_human_review": True,
        "blocked_companies": ["EvilCorp"],
    }
    resp2 = client.put("/api/v1/job-application-policies", json=pol_payload, headers=auth_headers)
    assert resp2.status_code == 200
    assert resp2.json()["minimum_match_score"] == 85.0


def test_job_recommendations_and_schedules_api(client: TestClient, auth_headers: dict[str, str]):
    # 1. Get recommendations
    rec_resp = client.get("/api/v1/job-recommendations", headers=auth_headers)
    assert rec_resp.status_code == 200

    # 2. Create schedule
    sched_payload = {
        "schedule_type": "HOURLY",
        "interval_hours": 4,
        "enabled": True,
    }
    sched_resp = client.post("/api/v1/job-schedules", json=sched_payload, headers=auth_headers)
    assert sched_resp.status_code == 201

    # 3. Process due schedules
    proc_resp = client.post("/api/v1/job-schedules/process-due", headers=auth_headers)
    assert proc_resp.status_code == 200


def test_cross_user_job_source_isolation(client: TestClient, auth_headers: dict[str, str], auth_headers_user2: dict[str, str]):
    # User 1 creates source
    payload = {"name": "User1 Private Source", "source_type": "ASHBY", "enabled": True}
    src_id = client.post("/api/v1/job-sources", json=payload, headers=auth_headers).json()["id"]

    # User 2 cannot access User 1's source
    get_resp = client.get(f"/api/v1/job-sources/{src_id}", headers=auth_headers_user2)
    assert get_resp.status_code == 404
