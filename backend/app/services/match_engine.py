from sqlalchemy.orm import Session

from app.models.candidate import CandidateProfile, CandidateSkill
from app.models.job_description import JobDescription
from app.schemas.match import EvidenceReference, MatchResult, SkillMatch
from app.services.evidence_service import get_evidence_for_skill, get_projects_for_skill
from app.services.skill_matching import match_skill_sets, normalize_skill

# Configurable Scoring Weights
REQUIRED_SKILLS_WEIGHT = 0.40
PREFERRED_SKILLS_WEIGHT = 0.15
EDUCATION_WEIGHT = 0.15
ROLE_WEIGHT = 0.10
LOCATION_WEIGHT = 0.10
EVIDENCE_WEIGHT = 0.10


class MatchEngine:
    """Deterministic, evidence-grounded Job Fit Match Engine."""

    def match_job_to_candidate(
        self,
        db: Session,
        job_description: JobDescription,
        candidate_profile: CandidateProfile,
    ) -> MatchResult:
        # Extract candidate skill names
        cand_skill_objs: list[CandidateSkill] = candidate_profile.skills or []
        cand_skills = [s.skill_name for s in cand_skill_objs]

        jd_req_skills = job_description.required_skills or []
        jd_pref_skills = job_description.preferred_skills or []

        # 1. Required Skills Matching
        matched_req_pairs, missing_req_skills = match_skill_sets(jd_req_skills, cand_skills)
        if jd_req_skills:
            required_skills_score = (len(matched_req_pairs) / len(jd_req_skills)) * 100.0
        else:
            required_skills_score = 100.0  # Neutral strategy when no required skills specified

        # 2. Preferred Skills Matching
        matched_pref_pairs, missing_pref_skills = match_skill_sets(jd_pref_skills, cand_skills)
        if jd_pref_skills:
            preferred_skills_score = (len(matched_pref_pairs) / len(jd_pref_skills)) * 100.0
        else:
            preferred_skills_score = 100.0  # Neutral strategy when no preferred skills specified

        skills_score = (required_skills_score * 0.70) + (preferred_skills_score * 0.30)

        # 3. Evidence Mapping & Evidence Strength Score
        matched_req_matches: list[SkillMatch] = []
        matched_pref_matches: list[SkillMatch] = []
        relevant_projects: list[dict] = []
        evidence_mapping: list[dict] = []
        confidence_scores: list[float] = []

        def build_skill_match(jd_skill: str, cand_skill: str) -> SkillMatch:
            projects = get_projects_for_skill(db, candidate_profile.id, cand_skill)
            evidence_records = get_evidence_for_skill(db, candidate_profile.id, cand_skill)

            ev_refs: list[EvidenceReference] = []
            has_verified = False

            for proj in projects:
                proj_dict = {
                    "id": str(proj.id),
                    "name": proj.name,
                    "description": proj.description,
                    "technologies": proj.technologies,
                }
                if proj_dict not in relevant_projects:
                    relevant_projects.append(proj_dict)

                ev_refs.append(
                    EvidenceReference(
                        evidence_id=proj.id,
                        evidence_type="project",
                        title=proj.name,
                        verified=False,
                    )
                )

            for ev in evidence_records:
                if ev.verified:
                    has_verified = True
                ev_refs.append(
                    EvidenceReference(
                        evidence_id=ev.id,
                        evidence_type=ev.evidence_type,
                        title=ev.title,
                        verified=ev.verified,
                    )
                )

            if ev_refs:
                status = "evidenced"
                conf = 1.0 if has_verified else 0.8
            else:
                status = "not_evidenced"
                conf = 0.5

            confidence_scores.append(conf)

            mapping_entry = {
                "skill": cand_skill,
                "job_skill": jd_skill,
                "evidence_status": status,
                "evidence_count": len(ev_refs),
                "has_verified_evidence": has_verified,
            }
            if mapping_entry not in evidence_mapping:
                evidence_mapping.append(mapping_entry)

            return SkillMatch(
                job_skill=jd_skill,
                candidate_skill=cand_skill,
                matched=True,
                confidence=conf,
                evidence_status=status,
                evidence=ev_refs,
            )

        for jd_s, cand_s in matched_req_pairs:
            matched_req_matches.append(build_skill_match(jd_s, cand_s))

        for jd_s, cand_s in matched_pref_pairs:
            matched_pref_matches.append(build_skill_match(jd_s, cand_s))

        if confidence_scores:
            evidence_score = (sum(confidence_scores) / len(confidence_scores)) * 100.0
        else:
            evidence_score = 50.0

        # 4. Education Alignment
        education_status = "insufficient_data"
        education_score = 50.0
        if job_description.education_requirements:
            cand_summary = (candidate_profile.summary or "").lower()
            cand_headline = (candidate_profile.headline or "").lower()
            if candidate_profile.graduation_year or "bachelor" in cand_summary or "computer science" in cand_summary or "bachelor" in cand_headline or "computer science" in cand_headline:
                education_status = "aligned"
                education_score = 100.0
        else:
            education_status = "insufficient_data"
            education_score = 50.0

        # 5. Location Alignment
        location_status = "insufficient_data"
        location_score = 50.0
        remote_pol = (job_description.remote_policy or "").lower()
        jd_loc = (job_description.location or "").lower()
        cand_loc = (candidate_profile.location or "").lower()

        if "remote" in remote_pol or "remote" in jd_loc:
            location_status = "aligned"
            location_score = 100.0
        elif cand_loc and jd_loc:
            if cand_loc in jd_loc or jd_loc in cand_loc:
                location_status = "aligned"
                location_score = 100.0
            else:
                location_status = "insufficient_data"
                location_score = 50.0

        # 6. Role Alignment
        role_status = "insufficient_data"
        role_score = 50.0
        jd_role = (job_description.role_title or "").lower()
        cand_pref_roles = (candidate_profile.preferred_roles or "").lower()
        cand_headline = (candidate_profile.headline or "").lower()

        if cand_pref_roles or cand_headline:
            if jd_role:
                role_words = [w for w in jd_role.split() if len(w) > 2]
                if any(w in cand_pref_roles or w in cand_headline for w in role_words):
                    role_status = "aligned"
                    role_score = 100.0

        # 7. Calculate Overall Job Fit Score
        overall_score = (
            (required_skills_score * REQUIRED_SKILLS_WEIGHT)
            + (preferred_skills_score * PREFERRED_SKILLS_WEIGHT)
            + (education_score * EDUCATION_WEIGHT)
            + (role_score * ROLE_WEIGHT)
            + (location_score * LOCATION_WEIGHT)
            + (evidence_score * EVIDENCE_WEIGHT)
        )
        overall_score = round(overall_score, 1)

        # 8. Strengths, Gaps, Insufficient Data
        strengths: list[str] = []
        gaps: list[str] = []
        insufficient_data: list[str] = []

        for m in matched_req_matches:
            if m.evidence_status == "evidenced":
                strengths.append(f"Required skill '{m.job_skill}' matched and supported by evidence.")
            else:
                strengths.append(f"Required skill '{m.job_skill}' matched in candidate profile.")
                insufficient_data.append(f"Required skill '{m.job_skill}' is listed but lacks supporting evidence records.")

        for m in matched_pref_matches:
            strengths.append(f"Preferred skill '{m.job_skill}' matched.")

        for miss in missing_req_skills:
            gaps.append(f"Missing required skill: '{miss}'.")

        for miss in missing_pref_skills:
            gaps.append(f"Missing preferred skill: '{miss}'.")

        if education_status == "aligned":
            strengths.append("Education background aligns with job requirements.")
        else:
            insufficient_data.append("Complete education details not specified in candidate profile.")

        if location_status == "aligned":
            strengths.append("Location preference / remote policy aligns with job location.")
        else:
            insufficient_data.append("Candidate relocation preference or location match not explicitly confirmed.")

        if role_status == "aligned":
            strengths.append("Target role aligns with candidate preferred roles.")
        else:
            insufficient_data.append("Candidate preferred role alignment not explicitly confirmed.")

        explanation = (
            f"Job Fit Score: {overall_score:.1f}/100.0.\n"
            f"Required Skills Alignment: {len(matched_req_pairs)}/{len(jd_req_skills) if jd_req_skills else 1} matched ({required_skills_score:.0f}%).\n"
            f"Preferred Skills Alignment: {len(matched_pref_pairs)}/{len(jd_pref_skills) if jd_pref_skills else 1} matched ({preferred_skills_score:.0f}%).\n"
            f"Evidence Strength Score: {evidence_score:.0f}%.\n"
            f"Education Status: {education_status}.\n"
            f"Location Status: {location_status}.\n"
            f"Role Status: {role_status}."
        )

        return MatchResult(
            overall_score=overall_score,
            skills_score=round(skills_score, 1),
            required_skills_score=round(required_skills_score, 1),
            preferred_skills_score=round(preferred_skills_score, 1),
            education_score=round(education_score, 1),
            location_score=round(location_score, 1),
            role_score=round(role_score, 1),
            evidence_score=round(evidence_score, 1),
            matched_required_skills=matched_req_matches,
            missing_required_skills=missing_req_skills,
            matched_preferred_skills=matched_pref_matches,
            missing_preferred_skills=missing_pref_skills,
            relevant_projects=relevant_projects,
            evidence_mapping=evidence_mapping,
            education_status=education_status,
            location_status=location_status,
            role_status=role_status,
            strengths=strengths,
            gaps=gaps,
            insufficient_data=insufficient_data,
            explanation=explanation,
        )
