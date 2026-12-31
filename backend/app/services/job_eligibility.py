from typing import Any
from app.models.job_discovery import JobListing, JobApplicationPolicy, JobSearchProfile
from app.models.job_match import JobMatch


class JobEligibilityService:
    @staticmethod
    def evaluate_eligibility(
        listing: JobListing,
        match: JobMatch | None,
        policy: JobApplicationPolicy | None,
        profile: JobSearchProfile | None,
    ) -> tuple[bool, list[str], bool]:
        reasons: list[str] = []
        eligible = True
        human_review_required = True

        if policy:
            human_review_required = policy.require_human_review

            # Match Score Threshold
            if match and match.overall_score < policy.minimum_match_score:
                eligible = False
                reasons.append(f"MATCH_SCORE_TOO_LOW (Score {match.overall_score}% < Min {policy.minimum_match_score}%)")

            # Blocked Companies
            comp_lower = listing.company_name.lower()
            blocked_comps = policy.blocked_companies or []
            if any(b.lower() in comp_lower for b in blocked_comps):
                eligible = False
                reasons.append(f"COMPANY_BLOCKED (Company '{listing.company_name}' is blacklisted)")

            # Blocked Keywords
            desc_lower = listing.description.lower()
            blocked_kws = policy.blocked_keywords or []
            blocked_kw_hits = [kw for kw in blocked_kws if kw.lower() in desc_lower]
            if blocked_kw_hits:
                eligible = False
                reasons.append(f"KEYWORD_BLOCKED (Found blocked keywords: {', '.join(blocked_kw_hits)})")

        if profile:
            # Required Keywords
            desc_lower = listing.description.lower()
            req_kws = profile.required_keywords or []
            missing_req_kw = [kw for kw in req_kws if kw.lower() not in desc_lower]
            if missing_req_kw:
                eligible = False
                reasons.append(f"MISSING_REQUIRED_KEYWORD (Missing keywords: {', '.join(missing_req_kw)})")

            # Excluded Companies
            exc_comps = profile.excluded_companies or []
            if any(exc.lower() in listing.company_name.lower() for exc in exc_comps):
                eligible = False
                reasons.append("COMPANY_EXCLUDED_BY_SEARCH_PROFILE")

        if eligible and not reasons:
            reasons.append("ELIGIBLE_FOR_PREPARATION")

        return eligible, reasons, human_review_required
