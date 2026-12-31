import httpx
from typing import Any
from app.schemas.job_discovery import NormalizedJob
from app.services.job_sources.base import JobSourceConnector, is_safe_external_url


class GenericJSONConnector(JobSourceConnector):
    async def discover_jobs(self, config: dict[str, Any], base_url: str | None = None) -> list[NormalizedJob]:
        endpoint = base_url or config.get("endpoint_url")
        if not endpoint or not is_safe_external_url(endpoint):
            return []

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(endpoint)
                if resp.status_code != 200:
                    return []
                data = resp.json()
            except Exception:
                return []

        mapping = config.get("mapping", {})
        id_key = mapping.get("id_key", "id")
        title_key = mapping.get("title_key", "title")
        company_key = mapping.get("company_key", "company")
        desc_key = mapping.get("description_key", "description")
        location_key = mapping.get("location_key", "location")
        url_key = mapping.get("url_key", "url")

        items = data if isinstance(data, list) else data.get("jobs", data.get("data", []))
        jobs: list[NormalizedJob] = []

        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            ext_id = str(item.get(id_key) or item.get("id") or f"json-{idx}")
            title = str(item.get(title_key) or item.get("title") or "Generic Role")
            comp = str(item.get(company_key) or config.get("company_name") or "Generic Employer")
            desc = str(item.get(desc_key) or item.get("description") or f"Role at {comp}")
            loc = str(item.get(location_key) or "Remote")
            url = str(item.get(url_key) or "")

            jobs.append(
                NormalizedJob(
                    source_type="GENERIC_JSON",
                    external_id=ext_id,
                    company_name=comp,
                    title=title,
                    description=desc,
                    location=loc,
                    canonical_url=url,
                    apply_url=url,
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
