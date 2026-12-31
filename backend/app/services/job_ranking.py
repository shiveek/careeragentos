from typing import Any
from app.models.job_discovery import JobListing, JobSearchProfile
from app.models.job_match import JobMatch


class JobRankingService:
    @staticmethod
    def rank_listing(listing: JobListing, match: JobMatch | None, profile: JobSearchProfile | None) -> tuple[float, list[str]]:
        reasons: list[str] = []
        score = 50.0

        if match:
            score += match.overall_score * 0.4
            reasons.append(f"+ Overall Match Fit Score: {match.overall_score}%")
            if match.skills_score:
                reasons.append(f"+ Skills Compatibility Score: {match.skills_score}%")

        if profile:
            # Title match
            title_lower = listing.title.lower()
            if any(role.lower() in title_lower for role in profile.target_roles):
                score += 15.0
                reasons.append(f"+ Target Role Match: {listing.title}")

            # Location match
            loc_lower = (listing.location or "remote").lower()
            if any(loc.lower() in loc_lower for loc in profile.target_locations) or "remote" in loc_lower:
                score += 10.0
                reasons.append(f"+ Location Alignment: {listing.location}")

            # Preferred keywords
            desc_lower = listing.description.lower()
            pref_hits = [kw for kw in profile.preferred_keywords if kw.lower() in desc_lower]
            if pref_hits:
                score += len(pref_hits) * 2.5
                reasons.append(f"+ Preferred Keywords Hit: {', '.join(pref_hits)}")

        # Cap score between 0 and 100
        final_score = round(min(100.0, max(0.0, score)), 1)
        return final_score, reasons
