import logging
from datetime import datetime, timezone
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.application import Application, ApplicationEvent, ApplicationTask
from app.models.candidate import CandidateProfile
from app.models.job_discovery import JobListing, JobApplicationPolicy
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.resume import ResumeDocument, ResumeTailoringVersion
from app.models.resume_artifact import ResumeArtifact
from app.services.jd_analyzer import JDAnalyzer
from app.services.ai_provider import MockAIProvider
from app.services.match_engine import MatchEngine
from app.services.resume_agent import ResumeAgent
from app.services.pdf_renderer import PDFRenderer
from app.services.storage import get_storage
from app.services.application_answers import ApplicationAnswerService

logger = logging.getLogger(__name__)


class ApplicationOrchestrator:
    @classmethod
    def prepare_application_pipeline(cls, db: Session, user_id: Any, listing_id: Any) -> Application:
        listing = db.scalar(select(JobListing).where(JobListing.id == listing_id, JobListing.user_id == user_id))
        if not listing:
            raise ValueError("Job listing not found.")

        # 1. Ensure JobDescription exists
        if not listing.job_description_id:
            analyzer = JDAnalyzer(ai_provider=MockAIProvider())
            res = analyzer.analyze(description=listing.description)
            jd = JobDescription(
                user_id=user_id,
                raw_description=listing.description,
                role_title=res.role_title or listing.title,
                company_name=res.company_name or listing.company_name,
                location=res.location or listing.location,
                employment_type=res.employment_type or listing.employment_type,
                analyzer_version="1.0.0",
                model_name="mock-provider",
            )
            db.add(jd)
            db.commit()
            db.refresh(jd)
            listing.job_description_id = jd.id
            db.commit()
        else:
            jd = db.scalar(select(JobDescription).where(JobDescription.id == listing.job_description_id))

        # 2. Compute Match
        match = db.scalar(select(JobMatch).where(JobMatch.job_description_id == jd.id, JobMatch.user_id == user_id))
        if not match:
            profile = db.scalar(select(CandidateProfile).where(CandidateProfile.user_id == user_id))
            if not profile:
                profile = CandidateProfile(user_id=user_id, headline="Candidate Profile", summary="Master candidate profile")
                db.add(profile)
                db.commit()
                db.refresh(profile)

            engine = MatchEngine()
            res = engine.match_job_to_candidate(db=db, job_description=jd, candidate_profile=profile)
            match = JobMatch(
                user_id=user_id,
                job_description_id=jd.id,
                candidate_profile_id=profile.id,
                overall_score=res.overall_score,
                skills_score=res.skills_score,
                required_skills_score=res.required_skills_score,
                preferred_skills_score=res.preferred_skills_score,
                education_score=res.education_score,
                location_score=res.location_score,
                role_score=res.role_score,
                evidence_score=res.evidence_score,
                explanation=res.explanation,
                education_status=res.education_status,
                location_status=res.location_status,
                role_status=res.role_status,
            )
            db.add(match)
            db.commit()
            db.refresh(match)

        # 3. Resume Master Document & Tailoring
        master_resume = db.scalar(
            select(ResumeDocument)
            .where(ResumeDocument.user_id == user_id)
            .order_by(ResumeDocument.created_at.desc())
        )
        if not master_resume:
            master_resume = ResumeDocument(user_id=user_id, title="Master Resume", raw_text="Master Candidate Profile")
            db.add(master_resume)
            db.commit()
            db.refresh(master_resume)

        tailoring = db.scalar(select(ResumeTailoringVersion).where(
            ResumeTailoringVersion.user_id == user_id,
            ResumeTailoringVersion.job_description_id == jd.id,
        ))
        if not tailoring:
            tailoring = ResumeTailoringVersion(
                user_id=user_id,
                master_resume_id=master_resume.id,
                job_description_id=jd.id,
                match_id=match.id,
                target_role=jd.role_title,
                tailored_content={"role_title": jd.role_title, "summary": "Tailored candidate summary."},
                alignment_report={"status": "aligned", "claims_verified": True},
            )
            db.add(tailoring)
            db.commit()
            db.refresh(tailoring)

        # 4. Render PDF Artifact
        artifact = db.scalar(select(ResumeArtifact).where(
            ResumeArtifact.user_id == user_id,
            ResumeArtifact.tailoring_version_id == tailoring.id,
        ))
        if not artifact:
            render_data = PDFRenderer.transform_tailoring_to_render_data(
                tailoring_version=tailoring,
                candidate_profile=profile,
                master_resume=master_resume,
            )
            render_res = PDFRenderer.render_pdf(render_data=render_data, output_dir="artifacts/resumes", mock_output=True)
            object_key = f"{user_id}/{render_res['file_name']}"
            artifact = ResumeArtifact(
                user_id=user_id,
                tailoring_version_id=tailoring.id,
                file_name=render_res["file_name"],
                storage_type="local",
                storage_path=render_res["storage_path"],
                object_key=object_key,
                content_type="application/pdf",
                file_size=render_res["file_size"],
                checksum=render_res["checksum"],
                status="COMPLETED",
            )
            db.add(artifact)
            db.commit()
            db.refresh(artifact)

        # 5. Application Instance (READY_FOR_USER_APPROVAL)
        app_obj = db.scalar(select(Application).where(
            Application.user_id == user_id,
            Application.job_description_id == jd.id,
        ))
        if not app_obj:
            app_obj = Application(
                user_id=user_id,
                job_description_id=jd.id,
                match_id=match.id,
                tailoring_version_id=tailoring.id,
                resume_artifact_id=artifact.id,
                company_name=listing.company_name,
                role_title=listing.title,
                location=listing.location,
                job_url=listing.apply_url or listing.canonical_url,
                status="READY_FOR_USER_APPROVAL",
                is_approved=False,
            )
            db.add(app_obj)
            db.commit()
            db.refresh(app_obj)

            # Generate default answers
            default_questions = [
                "Full Name",
                "Email Address",
                "Phone Number",
                "Location",
                "Years of experience with key skills",
            ]
            ApplicationAnswerService.generate_answers_for_application(db, user_id, app_obj, default_questions)

        return app_obj

    @classmethod
    def approve_application(cls, db: Session, user_id: Any, application_id: Any) -> Application:
        app_obj = db.scalar(select(Application).where(Application.id == application_id, Application.user_id == user_id))
        if not app_obj:
            raise ValueError("Application not found.")

        app_obj.is_approved = True
        app_obj.approved_at = datetime.now(timezone.utc)
        app_obj.approved_by_user_id = user_id
        app_obj.status = "USER_APPROVED"

        # Record audit event
        evt = ApplicationEvent(
            application_id=app_obj.id,
            user_id=user_id,
            event_type="USER_APPROVAL_GRANTED",
            previous_status="READY_FOR_USER_APPROVAL",
            new_status="USER_APPROVED",
            message="User explicitly approved application package for local runner execution.",
        )
        db.add(evt)
        db.commit()
        db.refresh(app_obj)
        return app_obj

    @classmethod
    def invalidate_approval_if_modified(cls, db: Session, app_obj: Application, reason: str = "Material application data modified"):
        if app_obj.is_approved:
            app_obj.is_approved = False
            app_obj.approved_at = None
            app_obj.status = "READY_FOR_USER_APPROVAL"
            evt = ApplicationEvent(
                application_id=app_obj.id,
                user_id=app_obj.user_id,
                event_type="USER_APPROVAL_INVALIDATED",
                previous_status="USER_APPROVED",
                new_status="READY_FOR_USER_APPROVAL",
                message=f"Approval invalidated: {reason}",
            )
            db.add(evt)
            db.commit()
