# Job Discovery Scheduling & Worker Protocol

## Scheduler Overview

The `JobDiscoveryScheduler` (`backend/app/services/job_scheduler.py`) provides persistent, database-backed locking for recurring discovery execution:

```text
Database Table: job_schedules
Columns: id, user_id, source_id, schedule_type, interval_hours, next_run_at, enabled
```

---

## Lock & Claim Protocol

To prevent duplicate execution across multiple backend container instances:
1. Query `job_schedules` where `enabled == True` and `(next_run_at == None or next_run_at <= now())`.
2. Immediately update `last_run_at` and `next_run_at = now() + interval_hours` inside a database transaction lock.
3. Run `JobDiscoveryService.run_discovery_for_source()`.
4. Record `JobDiscoveryRun` metrics.
