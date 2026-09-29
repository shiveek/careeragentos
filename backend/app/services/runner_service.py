from datetime import datetime, timezone, timedelta
import hashlib
import secrets
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select, or_, and_
from sqlalchemy.orm import Session

from app.models.application import Application, ApplicationTask
from app.models.runner import Runner
from app.services.application_service import ApplicationService, TaskNotFoundError


class RunnerError(Exception):
    """Base exception for runner operations."""
    pass


class RunnerNotFoundError(RunnerError):
    """Raised when a runner is not found."""
    pass


class RunnerAuthenticationError(RunnerError):
    """Raised when runner token authentication fails or runner is revoked."""
    pass


class EnrollmentCodeError(RunnerError):
    """Raised when enrollment code is invalid or expired."""
    pass


class TaskResumeError(RunnerError):
    """Raised when resuming a task fails."""
    pass


class RunnerService:
    MINIMUM_SUPPORTED_VERSION = "0.1.0"
    RECOMMENDED_VERSION = "0.1.0"
    LEASE_DURATION_MINUTES = 15

    @staticmethod
    def generate_token() -> str:
        """Generate a secure, random scoped runner token."""
        return f"ca_runner_{secrets.token_hex(32)}"

    @staticmethod
    def generate_enrollment_code() -> str:
        """Generate a short-lived one-time enrollment code."""
        return f"ENROLL-{secrets.token_hex(4).upper()}"

    @staticmethod
    def hash_token(token: str) -> str:
        """Hash a runner token or enrollment code using SHA-256."""
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @classmethod
    def enroll_runner(
        cls,
        db: Session,
        user_id: UUID,
        name: str,
        platform: str = "unknown",
        architecture: str = "x86_64",
        hostname: Optional[str] = None,
    ) -> tuple[Runner, str]:
        """User registers a pending runner and receives a one-time enrollment code."""
        code = cls.generate_enrollment_code()
        code_hash = cls.hash_token(code)
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=15)

        # Temporary dummy token_hash for PENDING runner
        dummy_hash = f"pending_{cls.hash_token(code)}"

        runner = Runner(
            user_id=user_id,
            name=name,
            platform=platform,
            architecture=architecture,
            hostname=hostname,
            version="0.1.0",
            status="PENDING",
            token_hash=dummy_hash,
            enrollment_code_hash=code_hash,
            enrollment_expires_at=expires_at,
            last_seen_at=None,
            revoked_at=None,
        )

        db.add(runner)
        db.commit()
        db.refresh(runner)

        return runner, code

    @classmethod
    def exchange_enrollment_code(cls, db: Session, enrollment_code: str) -> tuple[Runner, str]:
        """Runner exchanges a valid one-time enrollment code for a scoped runner token."""
        if not enrollment_code:
            raise EnrollmentCodeError("Enrollment code is required.")

        code_hash = cls.hash_token(enrollment_code.strip())
        now = datetime.now(timezone.utc)

        stmt = select(Runner).where(
            Runner.enrollment_code_hash == code_hash,
            Runner.status == "PENDING",
        )
        runner = db.scalar(stmt)

        if not runner:
            raise EnrollmentCodeError("Invalid or expired enrollment code.")

        enroll_exp = runner.enrollment_expires_at
        if enroll_exp and enroll_exp.tzinfo is None:
            enroll_exp = enroll_exp.replace(tzinfo=timezone.utc)

        if enroll_exp and enroll_exp < now:
            raise EnrollmentCodeError("Invalid or expired enrollment code.")

        plaintext_token = cls.generate_token()
        token_hash = cls.hash_token(plaintext_token)

        runner.status = "ONLINE"
        runner.token_hash = token_hash
        runner.enrollment_code_hash = None
        runner.enrollment_expires_at = None
        runner.last_seen_at = now

        db.commit()
        db.refresh(runner)

        return runner, plaintext_token

    @classmethod
    def register_runner(
        cls,
        db: Session,
        user_id: UUID,
        name: str,
        platform: str = "unknown",
        architecture: str = "x86_64",
        hostname: Optional[str] = None,
        version: str = "0.1.0",
    ) -> tuple[Runner, str]:
        """Directly register an active local runner and return (runner, plaintext_token)."""
        plaintext_token = cls.generate_token()
        token_hash = cls.hash_token(plaintext_token)
        now = datetime.now(timezone.utc)

        runner = Runner(
            user_id=user_id,
            name=name,
            platform=platform,
            architecture=architecture,
            hostname=hostname,
            version=version,
            status="ONLINE",
            token_hash=token_hash,
            last_seen_at=now,
            revoked_at=None,
        )

        db.add(runner)
        db.commit()
        db.refresh(runner)

        return runner, plaintext_token

    @classmethod
    def authenticate_runner(cls, db: Session, token: str) -> Runner:
        """Authenticate a runner token and verify it is not revoked."""
        if not token:
            raise RunnerAuthenticationError("Missing runner authentication token.")

        token_hash = cls.hash_token(token)
        stmt = select(Runner).where(Runner.token_hash == token_hash)
        runner = db.scalar(stmt)

        if not runner:
            raise RunnerAuthenticationError("Invalid runner token.")

        if runner.revoked_at is not None or runner.status == "REVOKED":
            raise RunnerAuthenticationError("Runner access token has been revoked.")

        return runner

    @classmethod
    def heartbeat(cls, db: Session, runner: Runner) -> Runner:
        """Record runner heartbeat and set status ONLINE."""
        runner.last_seen_at = datetime.now(timezone.utc)
        runner.status = "ONLINE"
        db.commit()
        db.refresh(runner)
        return runner

    @classmethod
    def revoke_runner(cls, db: Session, runner_id: UUID, user_id: UUID) -> Runner:
        """Revoke a runner owned by the user."""
        stmt = select(Runner).where(Runner.id == runner_id, Runner.user_id == user_id)
        runner = db.scalar(stmt)

        if not runner:
            raise RunnerNotFoundError("Runner not found or ownership mismatch.")

        runner.revoked_at = datetime.now(timezone.utc)
        runner.status = "REVOKED"
        db.commit()
        db.refresh(runner)
        return runner

    @classmethod
    def list_user_runners(cls, db: Session, user_id: UUID) -> list[Runner]:
        """List all runners registered for a user."""
        stmt = select(Runner).where(Runner.user_id == user_id).order_by(Runner.created_at.desc())
        return list(db.scalars(stmt).all())

    @classmethod
    def get_user_runner(cls, db: Session, runner_id: UUID, user_id: UUID) -> Runner:
        """Get single runner details for a user."""
        stmt = select(Runner).where(Runner.id == runner_id, Runner.user_id == user_id)
        runner = db.scalar(stmt)

        if not runner:
            raise RunnerNotFoundError("Runner not found or ownership mismatch.")

        return runner

    @classmethod
    def claim_task(cls, db: Session, runner: Runner) -> ApplicationTask | None:
        """
        Concurrency-safe transactional task claiming with lease management.
        Claims oldest QUEUED task OR task with expired lease belonging to runner's user.
        """
        now = datetime.now(timezone.utc)
        stmt = (
            select(ApplicationTask)
            .where(
                ApplicationTask.user_id == runner.user_id,
                or_(
                    ApplicationTask.status == "QUEUED",
                    and_(
                        ApplicationTask.status.in_(["ASSIGNED", "RUNNING"]),
                        ApplicationTask.lease_expires_at.is_not(None),
                        ApplicationTask.lease_expires_at < now,
                    ),
                ),
            )
            .order_by(ApplicationTask.created_at.asc())
            .with_for_update(skip_locked=True)
        )
        task = db.scalar(stmt)

        if not task:
            return None

        lease_expiry = now + timedelta(minutes=cls.LEASE_DURATION_MINUTES)
        task.status = "ASSIGNED"
        task.assigned_runner_id = runner.id
        task.started_at = now
        task.lease_acquired_at = now
        task.lease_expires_at = lease_expiry
        task.expires_at = lease_expiry

        db.commit()
        db.refresh(task)

        # Record task claimed event
        ApplicationService.record_event(
            db=db,
            application_id=task.application_id,
            user_id=task.user_id,
            event_type="TASK_CLAIMED",
            message=f"Task {task.id} ({task.task_type}) claimed by runner '{runner.name}' ({runner.id}).",
            event_metadata={"task_id": str(task.id), "runner_id": str(runner.id), "lease_expires_at": lease_expiry.isoformat()},
        )

        return task

    @classmethod
    def heartbeat_task(cls, db: Session, task_id: UUID, runner: Runner) -> ApplicationTask:
        """Update lease expiration time for an active task assigned to the runner's user."""
        stmt = select(ApplicationTask).where(
            ApplicationTask.id == task_id,
            ApplicationTask.user_id == runner.user_id,
        )
        task = db.scalar(stmt)

        if not task:
            raise TaskNotFoundError(f"Task {task_id} not found for runner owner.")

        now = datetime.now(timezone.utc)
        lease_expiry = now + timedelta(minutes=cls.LEASE_DURATION_MINUTES)
        task.lease_expires_at = lease_expiry
        task.expires_at = lease_expiry
        if task.status == "ASSIGNED":
            task.status = "RUNNING"

        db.commit()
        db.refresh(task)
        return task

    @classmethod
    def submit_task_result(
        cls,
        db: Session,
        task_id: UUID,
        runner: Runner,
        status_val: str,
        result: dict[str, Any] | None = None,
        error_message: str | None = None,
        requires_human_action: bool = False,
        message: str | None = None,
    ) -> ApplicationTask:
        """
        Submits task execution result with idempotency check.
        Updates task status, releases lease, and executes application state transitions.
        """
        stmt = select(ApplicationTask).where(
            ApplicationTask.id == task_id,
            ApplicationTask.user_id == runner.user_id,
        )
        task = db.scalar(stmt)

        if not task:
            raise TaskNotFoundError(f"Task {task_id} not found for runner owner.")

        # Idempotency check: if task already in final or target state, return without repeating events
        if task.status == status_val and task.completed_at is not None:
            return task

        now = datetime.now(timezone.utc)
        task.status = status_val
        task.result = result or {}
        task.error_message = error_message
        task.requires_human_action = requires_human_action
        task.completed_at = now
        task.lease_expires_at = None

        db.commit()
        db.refresh(task)

        # Application State Machine Transitions based on task result
        app_stmt = select(Application).where(Application.id == task.application_id)
        application = db.scalar(app_stmt)

        if application:
            if status_val == "COMPLETED":
                if application.status == "READY":
                    ApplicationService.transition_application(
                        db=db,
                        application_id=application.id,
                        user_id=runner.user_id,
                        new_status="PREPARED",
                        message=message or f"Task {task.task_type} completed successfully by runner.",
                    )
            elif status_val == "WAITING_FOR_HUMAN" or requires_human_action:
                ApplicationService.transition_application(
                    db=db,
                    application_id=application.id,
                    user_id=runner.user_id,
                    new_status="NEEDS_ACTION",
                    message=message or f"Human action required: {error_message or 'Checkpoint encountered'}",
                )

        # Record task result audit event
        ApplicationService.record_event(
            db=db,
            application_id=task.application_id,
            user_id=task.user_id,
            event_type="TASK_RESULT_SUBMITTED",
            message=message or f"Task {task.id} result: {status_val}",
            event_metadata={
                "task_id": str(task.id),
                "runner_id": str(runner.id),
                "task_status": status_val,
                "requires_human_action": requires_human_action,
            },
        )

        return task

    @classmethod
    def resume_task(cls, db: Session, task_id: UUID, user_id: UUID) -> ApplicationTask:
        """Candidate resumes a task halted at WAITING_FOR_HUMAN."""
        stmt = select(ApplicationTask).where(
            ApplicationTask.id == task_id,
            ApplicationTask.user_id == user_id,
        )
        task = db.scalar(stmt)

        if not task:
            raise TaskNotFoundError(f"Task {task_id} not found.")

        if task.status != "WAITING_FOR_HUMAN":
            raise TaskResumeError(f"Task {task_id} cannot be resumed because status is '{task.status}', not 'WAITING_FOR_HUMAN'.")

        task.status = "QUEUED"
        task.requires_human_action = False
        task.assigned_runner_id = None
        task.lease_acquired_at = None
        task.lease_expires_at = None

        db.commit()
        db.refresh(task)

        # Record resume audit event
        ApplicationService.record_event(
            db=db,
            application_id=task.application_id,
            user_id=user_id,
            event_type="TASK_RESUMED",
            message=f"Candidate resumed task {task.id} ({task.task_type}) after resolving human checkpoint.",
            event_metadata={"task_id": str(task.id)},
        )

        return task
