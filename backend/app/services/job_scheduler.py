import logging
from datetime import datetime, timezone, timedelta
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.job_discovery import JobSchedule, JobSource
from app.services.job_discovery_service import JobDiscoveryService

logger = logging.getLogger(__name__)


class JobDiscoveryScheduler:
    @classmethod
    async def process_due_schedules(cls, db: Session, user_id: Any | None = None) -> int:
        now = datetime.now(timezone.utc)
        stmt = select(JobSchedule).where(
            JobSchedule.enabled == True,
            (JobSchedule.next_run_at == None) | (JobSchedule.next_run_at <= now),
        )
        if user_id:
            stmt = stmt.where(JobSchedule.user_id == user_id)

        due_schedules = db.scalars(stmt).all()
        executed_count = 0

        for schedule in due_schedules:
            try:
                # Database-backed lock: update next_run_at immediately to claim schedule
                interval = schedule.interval_hours or 6
                schedule.last_run_at = now
                schedule.next_run_at = now + timedelta(hours=interval)
                db.commit()

                if schedule.source_id:
                    source = db.scalar(select(JobSource).where(JobSource.id == schedule.source_id))
                    if source and source.enabled:
                        await JobDiscoveryService.run_discovery_for_source(db, schedule.user_id, source)
                        executed_count += 1
            except Exception as e:
                logger.error(f"Error processing schedule {schedule.id}: {e}")

        return executed_count
