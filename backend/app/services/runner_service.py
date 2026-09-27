from datetime import datetime, timezone, timedelta
import hashlib
import secrets
from typing import Any
from uuid import UUID

from sqlalchemy import select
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


class RunnerService:
    @staticmethod
    def generate_token() -> str:
        """Generate a secure, random scoped runner token."""
        return f"ca_runner_{secrets.token_hex(32)}"

    @staticmethod
    def hash_token(token: str) -> str:
        """Hash a runner token using SHA-256."""
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @classmethod
    def register_runner(
        cls,
        db: Session,
        user_id: UUID,
        name: str,
        platform: str = "unknown",
        version: str = "0.1.0",
    ) -> tuple[Runner, str]:
        """Register a new local runner for the authenticated user and return (runner, plaintext_token)."""
        plaintext_token = cls.generate_token()
        token_hash = cls.hash_token(plaintext_token)

        runner = Runner(
            user_id=user_id,
            name=name,
            platform=platform,
            version=version,
            status="OFFLINE",
            token_hash=token_hash,
            last_seen_at=None,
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
        Concurrency-safe transactional task claiming strategy.
        Claims the oldest QUEUED task belonging to the runner's user.
        """
        stmt = (
            select(ApplicationTask)
            .where(
                ApplicationTask.user_id == runner.user_id,
                ApplicationTask.status == "QUEUED",
            )
            .order_by(ApplicationTask.created_at.asc())
            .with_for_update(skip_locked=True)
        )
        task = db.scalar(stmt)

        if not task:
            return None

        now = datetime.now(timezone.utc)
        task.status = "ASSIGNED"
        task.started_at = now
        task.expires_at = now + timedelta(minutes=15)
        db.commit()
        db.refresh(task)

        # Record task claimed event
        ApplicationService.record_event(
            db=db,
            application_id=task.application_id,
            user_id=task.user_id,
            event_type="TASK_CLAIMED",
            message=f"Task {task.id} ({task.task_type}) claimed by runner '{runner.name}' ({runner.id}).",
            event_metadata={"task_id": str(task.id), "runner_id": str(runner.id)},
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

        task.expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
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
        Submits task execution result, updates task status, and executes appropriate
        application state transitions via the central state machine.
        """
        stmt = select(ApplicationTask).where(
            ApplicationTask.id == task_id,
            ApplicationTask.user_id == runner.user_id,
        )
        task = db.scalar(stmt)

        if not task:
            raise TaskNotFoundError(f"Task {task_id} not found for runner owner.")

        now = datetime.now(timezone.utc)
        task.status = status_val
        task.result = result or {}
        task.error_message = error_message
        task.requires_human_action = requires_human_action
        task.completed_at = now

        db.commit()
        db.refresh(task)

        # Application State Machine Transitions based on task result
        app_stmt = select(Application).where(Application.id == task.application_id)
        application = db.scalar(app_stmt)

        if application:
            if status_val == "COMPLETED":
                # Advance state if appropriate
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
                    message=message or f"Human action required for application: {error_message or 'Checkpoint encountered'}",
                )

        # Record task result event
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
