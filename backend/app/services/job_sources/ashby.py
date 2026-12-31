import httpx
from typing import Any
from app.schemas.job_discovery import NormalizedJob
from app.services.job_sources.base import JobSourceConnector


class AshbyConnector(JobSourceConnector):
    async def discover_jobs(self, config: dict[str, Any], base_url: str | None = None) -> list[NormalizedJob]:
        board_name = config.get("board_name") or config.get("company_slug") or "example"
        url = base_url or f"https://api.ashbyhq.com/posting-api/job-board/{board_name}"
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    return []
                data = resp.json()
            except Exception:
                return []

        jobs: list[NormalizedJob] = []
        raw_jobs = data.get("jobs", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        for item in raw_jobs:
            ext_id = str(item.get("id") or item.get("jobId") or "")
            if not ext_id:
                continue
            title = item.get("title") or "Untitled Role"
            location = item.get("location") or item.get("locationName") or "Remote"
            comp = item.get("department") or config.get("company_name") or "Ashby Employer"
            desc = item.get("descriptionHtml") or item.get("description") or f"Role at {comp}"
            
            jobs.append(
                NormalizedJob(
                    source_type="ASHBY",
                    external_id=ext_id,
                    company_name=comp,
                    title=title,
                    description=desc,
                    location=location,
                    workplace_type="REMOTE" if "remote" in location.lower() else "HYBRID",
                    employment_type=item.get("employmentType", "FULL_TIME"),
                    canonical_url=item.get("jobUrl") or item.get("applyUrl"),
                    apply_url=item.get("applyUrl") or item.get("jobUrl"),
                    metadata=item,
                )
            )
        return jobs

    async def get_job(self, external_id: str, config: dict[str, Any], base_url: str | None = None) -> NormalizedJob | None:
        jobs = await self.discover_jobs(config, base_url)
        for j in jobs:
            if j.external_id == external_id:
                return j
        return None
