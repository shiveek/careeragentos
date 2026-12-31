import logging
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.candidate import CandidateProfile, CandidateSkill, CandidateProject, CandidateEvidence
from app.models.application import Application, ApplicationAnswer
from app.models.user import User

logger = logging.getLogger(__name__)


class ApplicationAnswerService:
    @classmethod
    def generate_answers_for_application(
        cls, db: Session, user_id: Any, application: Application, questions: list[str]
    ) -> list[ApplicationAnswer]:
        user = db.scalar(select(User).where(User.id == user_id))
        profile = db.scalar(select(CandidateProfile).where(CandidateProfile.user_id == user_id))
        skills = []
        projects = []
        evidences = []
        if profile:
            skills = db.scalars(select(CandidateSkill).where(CandidateSkill.candidate_profile_id == profile.id)).all()
            projects = db.scalars(select(CandidateProject).where(CandidateProject.candidate_profile_id == profile.id)).all()
            evidences = db.scalars(select(CandidateEvidence).where(CandidateEvidence.candidate_profile_id == profile.id)).all()

        skills_list = [s.skill_name for s in skills]
        ev_summary = "\n".join([f"- {e.title}: {e.description}" for e in evidences])

        answers: list[ApplicationAnswer] = []

        for q in questions:
            q_lower = q.lower()
            ans_text = ""
            verified = False
            requires_review = True

            # Match common questions with verified candidate KB evidence (never fabricate missing values)
            if "name" in q_lower or "full name" in q_lower:
                if user and user.full_name:
                    ans_text = user.full_name
                    verified = True
                    requires_review = False
                else:
                    ans_text = "UNKNOWN — Requires candidate name confirmation."
                    verified = False
                    requires_review = True
            elif "email" in q_lower:
                if user and user.email:
                    ans_text = user.email
                    verified = True
                    requires_review = False
                else:
                    ans_text = "UNKNOWN — Requires candidate email confirmation."
                    verified = False
                    requires_review = True
            elif "phone" in q_lower:
                ans_text = "UNKNOWN — Phone number not stored in candidate profile."
                verified = False
                requires_review = True
            elif "location" in q_lower or "address" in q_lower:
                if profile and profile.location:
                    ans_text = profile.location
                    verified = True
                    requires_review = False
                else:
                    ans_text = "UNKNOWN — Location not specified in candidate profile."
                    verified = False
                    requires_review = True
            elif "skill" in q_lower or "experience with" in q_lower or "technologies" in q_lower:
                if skills_list:
                    ans_text = ", ".join(skills_list[:8])
                    verified = True
                    requires_review = False
                else:
                    ans_text = "UNKNOWN — Requires candidate evidence confirmation."
                    requires_review = True
            elif "summary" in q_lower or "about yourself" in q_lower or "cover" in q_lower:
                if profile and profile.summary:
                    ans_text = profile.summary
                    verified = True
                    requires_review = False
                else:
                    ans_text = "UNKNOWN — Requires candidate review."
                    requires_review = True
            else:
                # Unknown / ungrounded question: NEVER INVENT AN ANSWER
                ans_text = "UNKNOWN — Requires human candidate input."
                verified = False
                requires_review = True

            ans_obj = ApplicationAnswer(
                application_id=application.id,
                user_id=user_id,
                question=q,
                answer=ans_text,
                source_type="grounded_evidence" if verified else "requires_human_input",
                verified=verified,
                requires_review=requires_review,
            )
            db.add(ans_obj)
            answers.append(ans_obj)

        db.commit()
        return answers
