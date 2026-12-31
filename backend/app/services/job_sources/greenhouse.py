import httpx
from typing import Any
from app.schemas.job_discovery import NormalizedJob
from app.services.job_sources.base import JobSourceConnector


class GreenhouseConnector(JobSourceConnector):
    async def discover_jobs(self, config: dict[str, Any], base_url: str | None = None) -> list[NormalizedJob]:
        board_token = config.get("board_token") or config.get("company_slug") or "example"
        url = base_url or f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    return []
                data = resp.json()
            except Exception:
                return []

        jobs: list[NormalizedJob] = []
        raw_jobs = data.get("jobs", []) if isinstance(data, dict) else []
        for item in raw_jobs:
            ext_id = str(item.get("id") or "")
            if not ext_id:
                continue
            title = item.get("title") or "Untitled Role"
            loc_info = item.get("location", {})
            location = loc_info.get("name") if isinstance(loc_info, dict) else str(loc_info)
            location = location or "Remote"
            comp = config.get("company_name") or board_token.capitalize()
            desc = item.get("content") or f"Role at {comp}"
            
            jobs.append(
                NormalizedJob(
                    source_type="GREENHOUSE",
                    external_id=ext_id,
                    company_name=comp,
                    title=title,
                    description=desc,
                    location=location,
                    workplace_type="REMOTE" if "remote" in location.lower() else "HYBRID",
                    employment_type="FULL_TIME",
                    canonical_url=item.get("absolute_url"),
                    apply_url=item.get("absolute_url"),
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
