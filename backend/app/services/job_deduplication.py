import hashlib
import re
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import select, or_

from app.models.job_discovery import JobListing
from app.schemas.job_discovery import NormalizedJob


class JobDeduplicationEngine:
    @staticmethod
    def compute_content_hash(company_name: str, title: str, location: str | None, description: str) -> str:
        """Compute deterministic SHA-256 fallback hash for normalized listing text."""
        clean_company = re.sub(r"\s+", " ", company_name.strip().lower())
        clean_title = re.sub(r"\s+", " ", title.strip().lower())
        clean_loc = re.sub(r"\s+", " ", (location or "remote").strip().lower())
        clean_desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", description).strip().lower())

        raw_str = f"{clean_company}|{clean_title}|{clean_loc}|{clean_desc}"
        return hashlib.sha256(raw_str.encode("utf-8")).hexdigest()

    @classmethod
    def find_existing_listing(cls, db: Session, user_id: Any, job: NormalizedJob) -> JobListing | None:
        content_hash = cls.compute_content_hash(job.company_name, job.title, job.location, job.description)

        # 1. Primary match: source_type + external_id
        if job.external_id:
            stmt1 = select(JobListing).where(
                JobListing.user_id == user_id,
                JobListing.external_id == str(job.external_id),
            )
            existing = db.scalar(stmt1)
            if existing:
                return existing

        # 2. Secondary match: canonical_url
        if job.canonical_url:
            stmt2 = select(JobListing).where(
                JobListing.user_id == user_id,
                JobListing.canonical_url == job.canonical_url,
            )
            existing = db.scalar(stmt2)
            if existing:
                return existing

        # 3. Fallback match: raw_text_hash
        stmt3 = select(JobListing).where(
            JobListing.user_id == user_id,
            JobListing.raw_text_hash == content_hash,
        )
        return db.scalar(stmt3)
