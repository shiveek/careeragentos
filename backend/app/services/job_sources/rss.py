import httpx
import xml.etree.ElementTree as ET
from typing import Any
from app.schemas.job_discovery import NormalizedJob
from app.services.job_sources.base import JobSourceConnector, is_safe_external_url


class RSSConnector(JobSourceConnector):
    async def discover_jobs(self, config: dict[str, Any], base_url: str | None = None) -> list[NormalizedJob]:
        feed_url = base_url or config.get("feed_url")
        if not feed_url or not is_safe_external_url(feed_url):
            return []

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(feed_url)
                if resp.status_code != 200:
                    return []
                xml_content = resp.text
            except Exception:
                return []

        jobs: list[NormalizedJob] = []
        try:
            root = ET.fromstring(xml_content)
            channel = root.find("channel")
            items = channel.findall("item") if channel is not None else root.findall("{http://www.w3.org/2005/Atom}entry")

            for idx, item in enumerate(items):
                title_elem = item.find("title") or item.find("{http://www.w3.org/2005/Atom}title")
                link_elem = item.find("link") or item.find("{http://www.w3.org/2005/Atom}link")
                desc_elem = item.find("description") or item.find("{http://www.w3.org/2005/Atom}content") or item.find("{http://www.w3.org/2005/Atom}summary")
                guid_elem = item.find("guid") or item.find("{http://www.w3.org/2005/Atom}id")

                title = title_elem.text if title_elem is not None and title_elem.text else "RSS Job Listing"
                url = link_elem.text if link_elem is not None and link_elem.text else (link_elem.attrib.get("href") if link_elem is not None else "")
                desc = desc_elem.text if desc_elem is not None and desc_elem.text else title
                ext_id = guid_elem.text if guid_elem is not None and guid_elem.text else (url or f"rss-{idx}")
                comp = config.get("company_name") or "RSS Feed Source"

                jobs.append(
                    NormalizedJob(
                        source_type="RSS",
                        external_id=str(ext_id),
                        company_name=comp,
                        title=title,
                        description=desc,
                        location="Remote",
                        canonical_url=url,
                        apply_url=url,
                    )
                )
        except Exception:
            pass

        return jobs

    async def get_job(self, external_id: str, config: dict[str, Any], base_url: str | None = None) -> NormalizedJob | None:
        jobs = await self.discover_jobs(config, base_url)
        for j in jobs:
            if j.external_id == external_id:
                return j
        return None
