import httpx
from typing import Any
from app.schemas.job_discovery import NormalizedJob
from app.services.job_sources.base import JobSourceConnector


class LeverConnector(JobSourceConnector):
    async def discover_jobs(self, config: dict[str, Any], base_url: str | None = None) -> list[NormalizedJob]:
        company = config.get("company_slug") or config.get("company") or "example"
        url = base_url or f"https://api.lever.co/v0/postings/{company}?mode=json"

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    return []
                data = resp.json()
            except Exception:
                return []

        jobs: list[NormalizedJob] = []
        raw_jobs = data if isinstance(data, list) else data.get("postings", [])
        for item in raw_jobs:
            ext_id = str(item.get("id") or "")
            if not ext_id:
                continue
            title = item.get("text") or "Untitled Role"
            categories = item.get("categories", {})
            location = categories.get("location") or "Remote"
            comp = config.get("company_name") or company.capitalize()
            desc = item.get("descriptionHtml") or item.get("description") or f"Role at {comp}"
            
            jobs.append(
                NormalizedJob(
                    source_type="LEVER",
                    external_id=ext_id,
                    company_name=comp,
                    title=title,
                    description=desc,
                    location=location,
                    workplace_type="REMOTE" if "remote" in location.lower() else "HYBRID",
                    employment_type=categories.get("commitment", "FULL_TIME"),
                    canonical_url=item.get("hostedUrl"),
                    apply_url=item.get("applyUrl") or item.get("hostedUrl"),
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
