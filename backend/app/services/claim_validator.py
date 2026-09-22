import re
from uuid import UUID

from app.models.resume import ResumeDocument
from app.schemas.match import MatchResult
from app.schemas.resume import ResumeAlignmentReport, ResumeClaimOutput, ResumeTailoringPlan


class ClaimValidator:
    """Deterministic validator that verifies AI-generated resume claims against Candidate KB and Master Resume."""

    def validate_plan(
        self,
        plan: ResumeTailoringPlan,
        master_resume: ResumeDocument,
        match_result: MatchResult,
        candidate_kb: dict,
    ) -> tuple[ResumeTailoringPlan, ResumeAlignmentReport]:
        """
        Validates all claims in the tailoring plan:
        1. Filters/rejects unsupported claims.
        2. Ensures no invented technologies/metrics/qualifications are accepted.
        3. Generates the Resume Alignment Report.
        """
        candidate_skills_lower = {s.lower() for s in candidate_kb.get("skills", [])}
        master_resume_lower = master_resume.raw_text.lower()
        
        # Build set of all supported tech/keywords
        supported_terms = set(candidate_skills_lower)
        for proj in candidate_kb.get("projects", []):
            if isinstance(proj, dict):
                techs = (proj.get("technologies") or "").lower()
                for t in re.split(r'[,;\s]+', techs):
                    if t.strip():
                        supported_terms.add(t.strip())

        # High-risk unsupported technology list to check strictly
        common_tech_checklist = [
            "docker", "kubernetes", "k8s", "aws", "azure", "gcp",
            "terraform", "kafka", "redis", "graphql", "go", "golang", "java", "c++"
        ]

        # Unsupported metric indicators
        metric_regex = re.compile(r'\b(millions?|billions?|100x|10x|50x|99\.99%)\b', re.IGNORECASE)

        # Unsupported title/seniority/experience indicators
        seniority_regex = re.compile(r'\b(architect|lead\s+systems?|senior\s+data\s+scientist|principal|director|10\s*years|\d+\s*years\s+experience)\b', re.IGNORECASE)

        validated_bullets: list[ResumeClaimOutput] = []
        warnings: list[str] = list(plan.warnings)
        unsupported_count = 0

        for claim in plan.rewritten_bullets:
            claim_text_lower = claim.tailored_claim.lower()
            is_valid = True
            rejection_reason = None

            # 1. Check for unsupported high-risk technologies
            for tech in common_tech_checklist:
                if tech in claim_text_lower:
                    # Verify if candidate has this tech in KB or Master Resume
                    if tech not in supported_terms and tech not in master_resume_lower:
                        is_valid = False
                        rejection_reason = f"Unsupported technology '{tech}' not found in candidate evidence or master resume."
                        break

            # 2. Check for invented metrics
            if is_valid and metric_regex.search(claim.tailored_claim):
                # Check if master resume contains this metric
                metric_match = metric_regex.search(claim.tailored_claim).group(0)
                if metric_match.lower() not in master_resume_lower:
                    is_valid = False
                    rejection_reason = f"Unsupported scale metric '{metric_match}' not evidenced in candidate data."

            # 3. Check for invented titles or seniority assertions
            if is_valid and seniority_regex.search(claim.tailored_claim):
                sen_match = seniority_regex.search(claim.tailored_claim).group(0)
                if sen_match.lower() not in master_resume_lower:
                    is_valid = False
                    rejection_reason = f"Unsupported title or experience level assertion '{sen_match}' not supported by candidate background."


            if is_valid:
                claim.accepted = True
                claim.rejection_reason = None
                # Mark verified if associated evidence exists
                if claim.evidence_ids:
                    claim.verified = True
                validated_bullets.append(claim)
            else:
                claim.accepted = False
                claim.rejection_reason = rejection_reason
                unsupported_count += 1
                warnings.append(f"Rejected claim '{claim.tailored_claim}': {rejection_reason}")

        # Update plan with approved bullets and warnings
        approved_plan = plan.model_copy()
        approved_plan.rewritten_bullets = [b for b in validated_bullets if b.accepted]
        approved_plan.warnings = warnings

        # Calculate alignment metrics
        jd_relevance = round(match_result.overall_score, 1)
        skill_alignment = round(match_result.skills_score, 1)
        project_relevance = round(len(match_result.relevant_projects) * 25.0, 1) if match_result.relevant_projects else 50.0
        project_relevance = min(100.0, project_relevance)
        evidence_coverage = round(match_result.evidence_score, 1)

        alignment_report = ResumeAlignmentReport(
            jd_relevance=jd_relevance,
            skill_alignment=skill_alignment,
            project_relevance=project_relevance,
            evidence_coverage=evidence_coverage,
            keyword_alignment=list(set(plan.keyword_alignment)),
            unsupported_claims_count=unsupported_count,
            warnings=warnings,
        )

        return approved_plan, alignment_report
