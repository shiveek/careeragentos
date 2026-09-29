# Cloud ↔ Local Runner Integration Architecture

## Overview

Phase 12 establishes production-grade REST API integration between the **CareerAgentOS Cloud API** (source of truth for candidate state, intelligence, and task queue) and the **Local Browser Runner** (`runner/`).

---

## Key Protocols & Integration Models

### 1. Runner Enrollment & Scoped Token Exchange
- **Web App**: User requests a runner enrollment code via `POST /api/v1/runners/enroll`. Returns short-lived code `ENROLL-XXXXXX` (valid 15 minutes).
- **Local Runner**: User enters code into local CLI (`careeragent-runner enroll <code/token>`). Local runner exchanges enrollment code via `POST /api/v1/runners/exchange`.
- **Token Security**: Plaintext token string `ca_runner_<hex>` returned to runner once; only SHA-256 `token_hash` is stored in PostgreSQL.

### 2. Concurrency-Safe Transactional Task Lease Strategy
- Claim endpoint `POST /api/v1/runner/tasks/claim` uses PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED`.
- Claims oldest `QUEUED` task OR task with expired lease (`lease_expires_at < now()`).
- Sets `status` = `ASSIGNED`, `assigned_runner_id` = `runner.id`, `lease_acquired_at` = `now()`, `lease_expires_at` = `now() + 15 minutes`.
- Runner maintains lease during long-running tasks via `POST /api/v1/runner/tasks/{task_id}/heartbeat`.

### 3. Idempotent Task Result Submission
- Submitting task results via `POST /api/v1/runner/tasks/{task_id}/result` is idempotent.
- Duplicate submission of identical status returns HTTP 200 without creating duplicate audit events or duplicate state machine transitions.

### 4. Human Checkpoint Return & Task Resume
- Encountering CAPTCHA, MFA, unverified candidate answers, or legal attestations sets task status `WAITING_FOR_HUMAN` and application status `NEEDS_ACTION`.
- Candidate resolves checkpoint on local machine and calls `POST /api/v1/application-tasks/{task_id}/resume` to re-queue the task (`status = "QUEUED"`).

---

## REST API Summary

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/runners/enroll` | JWT User | Generate one-time 15-minute enrollment code |
| `POST` | `/api/v1/runners/exchange` | Public | Exchange enrollment code for scoped runner token |
| `GET` | `/api/v1/runners` | JWT User | List user's runners with status and last heartbeat |
| `POST` | `/api/v1/runners/{id}/heartbeat` | Runner Token | Heartbeat updating `last_seen_at` and status `ONLINE` |
| `POST` | `/api/v1/runners/{id}/revoke` | JWT User | Immediately revoke runner access |
| `POST` | `/api/v1/runner/tasks/claim` | Runner Token | Transactional lease claim (`SKIP LOCKED`) |
| `POST` | `/api/v1/runner/tasks/{id}/heartbeat` | Runner Token | Extend task lease expiry |
| `POST` | `/api/v1/runner/tasks/{id}/result` | Runner Token | Submit idempotent task result |
| `POST` | `/api/v1/application-tasks/{id}/resume` | JWT User | Resume task halted at `WAITING_FOR_HUMAN` |
