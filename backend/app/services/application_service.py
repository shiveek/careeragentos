from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from app.models.application import (
    Application,
    ApplicationAnswer,
    ApplicationEvent,
    ApplicationTask,
)
from app.models.candidate import CandidateProfile
from app.models.job_description import JobDescription
from app.models.job_match import JobMatch
from app.models.resume import ResumeTailoringVersion
from app.models.resume_artifact import ResumeArtifact
from app.schemas.application import ApplicationCreate, ApplicationUpdate
from app.services.application_state import (
    ACTIVE_STATUSES,
    ApplicationStatus,
    validate_status_transition,
)


class ApplicationNotFoundError(Exception):
    """Raised when an application is not found or user lacks access."""
    pass


class DuplicateApplicationError(Exception):
    """Raised when an active application already exists for the job/company."""
    pass


class InvalidRelationshipError(Exception):
    """Raised when entity ownership or relationship constraints fail."""
    pass


class TaskNotFoundError(Exception):
    """Raised when an application task is not found."""
    pass


class AnswerNotFoundError(Exception):
    """Raised when an application answer is not found."""
    pass


class ApplicationService:
    @staticmethod
    def create_application(
        db: Session,
        user_id: UUID,
        application_in: ApplicationCreate,
    ) -> Application:
        # 1. Validate JD ownership
        jd = db.scalar(
            select(JobDescription).where(
                and_(
                    JobDescription.id == application_in.job_description_id,
                    JobDescription.user_id == user_id,
                )
            )
        )
        if not jd:
            raise InvalidRelationshipError(
                f"JobDescription {application_in.job_description_id} not found or does not belong to current user."
            )

        # 2. Validate Match ownership & consistency
        match = db.scalar(
            select(JobMatch).where(
                and_(
                    JobMatch.id == application_in.match_id,
                    JobMatch.user_id == user_id,
                )
            )
        )
        if not match:
            raise InvalidRelationshipError(
                f"JobMatch {application_in.match_id} not found or does not belong to current user."
            )
        if match.job_description_id != jd.id:
            raise InvalidRelationshipError(
                f"JobMatch {match.id} does not belong to JobDescription {jd.id}."
            )

        # 3. Validate TailoringVersion ownership & consistency
        tailoring_version = db.scalar(
            select(ResumeTailoringVersion).where(
                and_(
                    ResumeTailoringVersion.id == application_in.tailoring_version_id,
                    ResumeTailoringVersion.user_id == user_id,
                )
            )
        )
        if not tailoring_version:
            raise InvalidRelationshipError(
                f"ResumeTailoringVersion {application_in.tailoring_version_id} not found or does not belong to current user."
            )
        if tailoring_version.job_description_id != jd.id:
            raise InvalidRelationshipError(
                f"ResumeTailoringVersion {tailoring_version.id} does not belong to JobDescription {jd.id}."
            )
        if tailoring_version.match_id != match.id:
            raise InvalidRelationshipError(
                f"ResumeTailoringVersion {tailoring_version.id} does not belong to JobMatch {match.id}."
            )

        # 4. Validate ResumeArtifact ownership & consistency (if provided)
        resume_artifact: Optional[ResumeArtifact] = None
        if application_in.resume_artifact_id:
            resume_artifact = db.scalar(
                select(ResumeArtifact).where(
                    and_(
                        ResumeArtifact.id == application_in.resume_artifact_id,
                        ResumeArtifact.user_id == user_id,
                    )
                )
            )
            if not resume_artifact:
                raise InvalidRelationshipError(
                    f"ResumeArtifact {application_in.resume_artifact_id} not found or does not belong to current user."
                )
            if resume_artifact.tailoring_version_id != tailoring_version.id:
                raise InvalidRelationshipError(
                    f"ResumeArtifact {resume_artifact.id} does not belong to ResumeTailoringVersion {tailoring_version.id}."
                )

        # Fallback values from JD if not explicitly provided
        company_name = application_in.company_name or jd.company_name
        role_title = application_in.role_title or jd.role_title
        location = application_in.location or jd.location

        # 5. Check for duplicate active application
        query = select(Application).where(
            and_(
                Application.user_id == user_id,
                Application.status.in_(ACTIVE_STATUSES),
            )
        )
        existing_apps = db.scalars(query).all()
        for app in existing_apps:
            # Check matching company name & role title & job URL
            same_company = company_name and app.company_name and (company_name.strip().lower() == app.company_name.strip().lower())
            same_role = role_title and app.role_title and (role_title.strip().lower() == app.role_title.strip().lower())
            same_url = application_in.job_url and app.job_url and (application_in.job_url.strip() == app.job_url.strip())

            if (same_company and same_role) or (same_url and same_url != ""):
                raise DuplicateApplicationError(
                    f"An active application already exists for {company_name} - {role_title}."
                )

        # 6. Preserve Application Snapshot
        snapshot = {
            "company_name": company_name,
            "role_title": role_title,
            "location": location,
            "job_url": application_in.job_url,
            "source": application_in.source,
            "job_description_id": str(jd.id),
            "match_id": str(match.id),
            "match_score": match.overall_score,
            "tailoring_version_id": str(tailoring_version.id),
            "resume_artifact_id": str(resume_artifact.id) if resume_artifact else None,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        # 7. Create Application Record
        application = Application(
            user_id=user_id,
            job_description_id=jd.id,
            match_id=match.id,
            tailoring_version_id=tailoring_version.id,
            resume_artifact_id=resume_artifact.id if resume_artifact else None,
            company_name=company_name,
            role_title=role_title,
            location=location,
            job_url=application_in.job_url,
            source=application_in.source,
            status=ApplicationStatus.READY.value,
            priority=application_in.priority,
            snapshot=snapshot,
            notes=application_in.notes,
        )
        db.add(application)
        db.commit()
        db.refresh(application)

        # 8. Record Immutable APPLICATION_CREATED Event
        event = ApplicationEvent(
            application_id=application.id,
            user_id=user_id,
            event_type="APPLICATION_CREATED",
            previous_status=None,
            new_status=application.status,
            message=f"Application created for {company_name} - {role_title}.",
            event_metadata=snapshot,
        )
        db.add(event)
        db.commit()

        return application

    @staticmethod
    def get_application(
        db: Session,
        application_id: UUID,
        user_id: UUID,
    ) -> Application:
        app = db.scalar(
            select(Application).where(
                and_(
                    Application.id == application_id,
                    Application.user_id == user_id,
                )
            )
        )
        if not app:
            raise ApplicationNotFoundError(f"Application {application_id} not found.")
        return app

    @staticmethod
    def list_applications(
        db: Session,
        user_id: UUID,
        status: Optional[str] = None,
        company_name: Optional[str] = None,
    ) -> list[Application]:
        stmt = select(Application).where(Application.user_id == user_id)
        if status:
            stmt = stmt.where(Application.status == status)
        if company_name:
            stmt = stmt.where(Application.company_name.ilike(f"%{company_name}%"))
        stmt = stmt.order_by(Application.created_at.desc())
        return list(db.scalars(stmt).all())

    @staticmethod
    def update_application_metadata(
        db: Session,
        application_id: UUID,
        user_id: UUID,
        update_in: ApplicationUpdate,
    ) -> Application:
        app = ApplicationService.get_application(db, application_id, user_id)
        
        updated_fields = []
        if update_in.company_name is not None:
            app.company_name = update_in.company_name
            updated_fields.append("company_name")
        if update_in.role_title is not None:
            app.role_title = update_in.role_title
            updated_fields.append("role_title")
        if update_in.location is not None:
            app.location = update_in.location
            updated_fields.append("location")
        if update_in.job_url is not None:
            app.job_url = update_in.job_url
            updated_fields.append("job_url")
        if update_in.source is not None:
            app.source = update_in.source
            updated_fields.append("source")
        if update_in.priority is not None:
            app.priority = update_in.priority
            updated_fields.append("priority")
        if update_in.notes is not None:
            app.notes = update_in.notes
            updated_fields.append("notes")

        if updated_fields:
            db.commit()
            db.refresh(app)
            # Record audit event
            event = ApplicationEvent(
                application_id=app.id,
                user_id=user_id,
                event_type="APPLICATION_METADATA_UPDATED",
                previous_status=app.status,
                new_status=app.status,
                message=f"Updated metadata fields: {', '.join(updated_fields)}.",
            )
            db.add(event)
            db.commit()

        return app

    @staticmethod
    def prepare_application(
        db: Session,
        application_id: UUID,
        user_id: UUID,
    ) -> dict[str, Any]:
        app = ApplicationService.get_application(db, application_id, user_id)
        
        missing_requirements = []

        # Check candidate profile
        profile = db.scalar(
            select(CandidateProfile).where(CandidateProfile.user_id == user_id)
        )
        if not profile:
            missing_requirements.append("candidate_profile")

        # Check resume artifact
        if not app.resume_artifact_id:
            missing_requirements.append("resume_artifact")
        else:
            artifact = db.scalar(
                select(ResumeArtifact).where(
                    and_(
                        ResumeArtifact.id == app.resume_artifact_id,
                        ResumeArtifact.user_id == user_id,
                    )
                )
            )
            if not artifact or artifact.status != "COMPLETED":
                missing_requirements.append("resume_artifact")

        ready = len(missing_requirements) == 0

        task_id: Optional[UUID] = None
        if ready:
            # Transition to PREPARED if currently READY
            if app.status == ApplicationStatus.READY.value:
                ApplicationService.transition_application(
                    db=db,
                    application_id=app.id,
                    user_id=user_id,
                    new_status=ApplicationStatus.PREPARED.value,
                    message="Application prepared and ready for execution.",
                )

            # Create PREPARE_APPLICATION task record
            task_payload = {
                "task_id": None, # Will set after task created
                "application_id": str(app.id),
                "task_type": "PREPARE_APPLICATION",
                "job_url": app.job_url,
                "resume_artifact_id": str(app.resume_artifact_id) if app.resume_artifact_id else None,
                "requires_human_action": False,
            }
            task = ApplicationTask(
                application_id=app.id,
                user_id=user_id,
                task_type="PREPARE_APPLICATION",
                status="QUEUED",
                payload=task_payload,
                requires_human_action=False,
            )
            db.add(task)
            db.commit()
            db.refresh(task)

            # Update payload with task_id
            task_payload["task_id"] = str(task.id)
            task.payload = task_payload
            db.commit()
            
            task_id = task.id

            # Emit event
            event = ApplicationEvent(
                application_id=app.id,
                user_id=user_id,
                event_type="APPLICATION_PREPARED",
                previous_status=app.status,
                new_status=app.status,
                message="Application readiness checks passed.",
                event_metadata={"task_id": str(task.id)},
            )
            db.add(event)
            db.commit()

        return {
            "ready": ready,
            "missing_requirements": missing_requirements,
            "task_id": task_id,
        }

    @staticmethod
    def transition_application(
        db: Session,
        application_id: UUID,
        user_id: UUID,
        new_status: str,
        message: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Application:
        app = ApplicationService.get_application(db, application_id, user_id)
        
        # Validate transition using state machine
        validate_status_transition(app.status, new_status)

        previous_status = app.status
        app.status = new_status
        if new_status == ApplicationStatus.SUBMITTED.value and app.applied_at is None:
            app.applied_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(app)

        # Emit STATUS_CHANGED immutable event
        event = ApplicationEvent(
            application_id=app.id,
            user_id=user_id,
            event_type="STATUS_CHANGED",
            previous_status=previous_status,
            new_status=new_status,
            message=message or f"Status changed from {previous_status} to {new_status}.",
            event_metadata=metadata,
        )
        db.add(event)
        db.commit()

        return app

    @staticmethod
    def delete_application(
        db: Session,
        application_id: UUID,
        user_id: UUID,
    ) -> bool:
        app = ApplicationService.get_application(db, application_id, user_id)
        db.delete(app)
        db.commit()
        return True

    @staticmethod
    def record_event(
        db: Session,
        application_id: UUID,
        user_id: UUID,
        event_type: str,
        message: Optional[str] = None,
        previous_status: Optional[str] = None,
        new_status: Optional[str] = None,
        event_metadata: Optional[dict[str, Any]] = None,
    ) -> ApplicationEvent:
        event = ApplicationEvent(
            application_id=application_id,
            user_id=user_id,
            event_type=event_type,
            previous_status=previous_status,
            new_status=new_status,
            message=message,
            event_metadata=event_metadata,
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        return event

    # --- Events ---

    @staticmethod
    def list_application_events(
        db: Session,
        application_id: UUID,
        user_id: UUID,
    ) -> list[ApplicationEvent]:
        # Ensure application ownership
        ApplicationService.get_application(db, application_id, user_id)
        
        stmt = (
            select(ApplicationEvent)
            .where(
                and_(
                    ApplicationEvent.application_id == application_id,
                    ApplicationEvent.user_id == user_id,
                )
            )
            .order_by(ApplicationEvent.created_at.asc())
        )
        return list(db.scalars(stmt).all())

    # --- Answers ---

    @staticmethod
    def create_answer(
        db: Session,
        application_id: UUID,
        user_id: UUID,
        question: str,
        answer: str,
        source_type: str = "user_provided",
        verified: bool = False,
        requires_review: bool = False,
    ) -> ApplicationAnswer:
        # Validate application ownership
        app = ApplicationService.get_application(db, application_id, user_id)

        app_answer = ApplicationAnswer(
            application_id=app.id,
            user_id=user_id,
            question=question,
            answer=answer,
            source_type=source_type,
            verified=verified,
            requires_review=requires_review,
        )
        db.add(app_answer)
        db.commit()
        db.refresh(app_answer)

        # Emit audit event
        event = ApplicationEvent(
            application_id=app.id,
            user_id=user_id,
            event_type="ANSWER_ADDED",
            previous_status=app.status,
            new_status=app.status,
            message=f"Added answer for question: '{question[:50]}...'",
        )
        db.add(event)
        db.commit()

        return app_answer

    @staticmethod
    def list_answers(
        db: Session,
        application_id: UUID,
        user_id: UUID,
    ) -> list[ApplicationAnswer]:
        ApplicationService.get_application(db, application_id, user_id)
        stmt = (
            select(ApplicationAnswer)
            .where(
                and_(
                    ApplicationAnswer.application_id == application_id,
                    ApplicationAnswer.user_id == user_id,
                )
            )
            .order_by(ApplicationAnswer.created_at.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def update_answer(
        db: Session,
        application_id: UUID,
        answer_id: UUID,
        user_id: UUID,
        question: Optional[str] = None,
        answer: Optional[str] = None,
        source_type: Optional[str] = None,
        verified: Optional[bool] = None,
        requires_review: Optional[bool] = None,
    ) -> ApplicationAnswer:
        ApplicationService.get_application(db, application_id, user_id)
        
        ans = db.scalar(
            select(ApplicationAnswer).where(
                and_(
                    ApplicationAnswer.id == answer_id,
                    ApplicationAnswer.application_id == application_id,
                    ApplicationAnswer.user_id == user_id,
                )
            )
        )
        if not ans:
            raise AnswerNotFoundError(f"Answer {answer_id} not found.")

        if question is not None:
            ans.question = question
        if answer is not None:
            ans.answer = answer
        if source_type is not None:
            ans.source_type = source_type
        if verified is not None:
            ans.verified = verified
        if requires_review is not None:
            ans.requires_review = requires_review

        db.commit()
        db.refresh(ans)
        return ans

    @staticmethod
    def delete_answer(
        db: Session,
        application_id: UUID,
        answer_id: UUID,
        user_id: UUID,
    ) -> bool:
        ApplicationService.get_application(db, application_id, user_id)
        ans = db.scalar(
            select(ApplicationAnswer).where(
                and_(
                    ApplicationAnswer.id == answer_id,
                    ApplicationAnswer.application_id == application_id,
                    ApplicationAnswer.user_id == user_id,
                )
            )
        )
        if not ans:
            raise AnswerNotFoundError(f"Answer {answer_id} not found.")

        db.delete(ans)
        db.commit()
        return True

    # --- Tasks ---

    @staticmethod
    def create_task(
        db: Session,
        application_id: UUID,
        user_id: UUID,
        task_type: str,
        payload: dict[str, Any],
        requires_human_action: bool = False,
    ) -> ApplicationTask:
        app = ApplicationService.get_application(db, application_id, user_id)

        task = ApplicationTask(
            application_id=app.id,
            user_id=user_id,
            task_type=task_type,
            status="WAITING_FOR_HUMAN" if requires_human_action else "QUEUED",
            payload=payload,
            requires_human_action=requires_human_action,
        )
        db.add(task)
        db.commit()
        db.refresh(task)

        # Emit audit event
        event_type = "HUMAN_ACTION_REQUIRED" if requires_human_action else "TASK_CREATED"
        event = ApplicationEvent(
            application_id=app.id,
            user_id=user_id,
            event_type=event_type,
            previous_status=app.status,
            new_status=app.status,
            message=f"Created task '{task_type}' (human_action={requires_human_action}).",
            event_metadata={"task_id": str(task.id)},
        )
        db.add(event)
        db.commit()

        return task

    @staticmethod
    def list_application_tasks(
        db: Session,
        application_id: UUID,
        user_id: UUID,
    ) -> list[ApplicationTask]:
        ApplicationService.get_application(db, application_id, user_id)
        stmt = (
            select(ApplicationTask)
            .where(
                and_(
                    ApplicationTask.application_id == application_id,
                    ApplicationTask.user_id == user_id,
                )
            )
            .order_by(ApplicationTask.created_at.desc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def list_user_tasks(
        db: Session,
        user_id: UUID,
        status: Optional[str] = None,
    ) -> list[ApplicationTask]:
        stmt = select(ApplicationTask).where(ApplicationTask.user_id == user_id)
        if status:
            stmt = stmt.where(ApplicationTask.status == status)
        stmt = stmt.order_by(ApplicationTask.created_at.desc())
        return list(db.scalars(stmt).all())

    @staticmethod
    def get_task(
        db: Session,
        task_id: UUID,
        user_id: UUID,
    ) -> ApplicationTask:
        task = db.scalar(
            select(ApplicationTask).where(
                and_(
                    ApplicationTask.id == task_id,
                    ApplicationTask.user_id == user_id,
                )
            )
        )
        if not task:
            raise TaskNotFoundError(f"ApplicationTask {task_id} not found.")
        return task

    @staticmethod
    def cancel_task(
        db: Session,
        task_id: UUID,
        user_id: UUID,
    ) -> ApplicationTask:
        task = ApplicationService.get_task(db, task_id, user_id)
        if task.status in ("COMPLETED", "FAILED", "CANCELLED", "EXPIRED"):
            return task

        task.status = "CANCELLED"
        db.commit()
        db.refresh(task)

        # Emit audit event
        event = ApplicationEvent(
            application_id=task.application_id,
            user_id=user_id,
            event_type="TASK_CANCELLED",
            previous_status=None,
            new_status=None,
            message=f"Task {task.id} ('{task.task_type}') was cancelled.",
            event_metadata={"task_id": str(task.id)},
        )
        db.add(event)
        db.commit()

        return task
