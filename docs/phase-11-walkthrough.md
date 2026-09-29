# Phase 11 Walkthrough — Local Browser Runner

## Executive Summary

Phase 11 introduces the **Local Browser Runner** (`runner/`), bringing client-side browser automation execution capabilities to CareerAgentOS. The local runner operates as a secure execution worker communicating with the cloud backend REST APIs (`/api/v1/runners` and `/api/v1/runner/tasks`).

---

## 1. Verified Baseline State

- **Environment**: FastAPI, PostgreSQL 17, Redis 7, SQLAlchemy 2.x, Alembic (`a1b2c3d4e5f6`), Argon2 auth, Playwright.
- **Backend Test Suite**: 152 passed in 19.63s (`pytest backend/tests`).
- **Runner Test Suite**: 18 passed in 0.46s (`pytest runner/tests`).
- **Alembic Migration**: `a1b2c3d4e5f6_create_runners_table.py` (`runners` table).

---

## 2. Implemented Runner Components

1. **`Runner` Model & Schema**: Hashed scoped tokens, status tracking (`OFFLINE`, `ONLINE`, `REVOKED`), `last_seen_at` heartbeat.
2. **Backend REST APIs**:
   - `POST /api/v1/runners/register`
   - `GET /api/v1/runners`
   - `GET /api/v1/runners/{runner_id}`
   - `POST /api/v1/runners/{runner_id}/heartbeat`
   - `POST /api/v1/runners/{runner_id}/revoke`
   - `POST /api/v1/runner/tasks/claim` (Transactional skip locked task claim)
   - `POST /api/v1/runner/tasks/{task_id}/heartbeat`
   - `POST /api/v1/runner/tasks/{task_id}/result`
3. **Local Runner Application** (`runner/app/`):
   - `config.py`: Environment configuration loader.
   - `auth.py`: Token storage & header generation.
   - `client.py`: Async REST client for cloud backend APIs.
   - `url_validator.py`: Strict scheme & hostname security sanitizer.
   - `browser.py`: Playwright `BrowserManager` lifecycle.
   - `checkpoints.py`: `HumanCheckpointError` & detection engine.
   - `connectors/`: `ApplicationConnector` interface & `MockJobSiteConnector`.
   - `execution.py`: `ApplicationExecutor` task dispatcher & payload validator.
   - `task_worker.py`: Async worker loop polling for tasks & submitting results.
   - `main.py`: CLI entrypoint (`login`, `status`, `start`).

---

## 3. End-to-End MockJobSite Verification Workflow

1. PostgreSQL + Redis + FastAPI backend running.
2. Register runner via `POST /api/v1/runners/register` $\rightarrow$ Plaintext token issued (`ca_runner_...`).
3. Candidate application created and prepared $\rightarrow$ `PREPARE_APPLICATION` task status `QUEUED`.
4. Local Runner worker claims task via `POST /api/v1/runner/tasks/claim` $\rightarrow$ Status `ASSIGNED`.
5. Local Runner opens Playwright context, runs `MockJobSiteConnector`.
6. Results submitted via `POST /api/v1/runner/tasks/{task_id}/result`:
   - Normal completion: Task status `COMPLETED`, application status `PREPARED`.
   - Simulated checkpoint: Task status `WAITING_FOR_HUMAN`, application status `NEEDS_ACTION`.

---

## 4. Verification Matrix Summary

| Feature / Component | Backend API | Local Runner | Automated Test | Status |
|---|:---:|:---:|:---:|:---:|
| Runner Registration & Token Issuance | ✅ | ✅ | ✅ | Implemented & Verified |
| Runner Heartbeat (`ONLINE`) | ✅ | ✅ | ✅ | Implemented & Verified |
| Runner Revocation | ✅ | ✅ | ✅ | Implemented & Verified |
| Transactional Task Claiming | ✅ | ✅ | ✅ | Implemented & Verified |
| Task Heartbeat Lease | ✅ | ✅ | ✅ | Implemented & Verified |
| Playwright Browser Lifecycle | — | ✅ | ✅ | Implemented & Verified |
| Connector Architecture | — | ✅ | ✅ | Implemented & Verified |
| MockJobSite Test Connector | — | ✅ | ✅ | Implemented & Verified |
| Human Checkpoint Detector | — | ✅ | ✅ | Implemented & Verified |
| URL Security Validator | — | ✅ | ✅ | Implemented & Verified |
| Cross-User Multi-Tenant Isolation | ✅ | ✅ | ✅ | Implemented & Verified |

---

## 5. Test Output Summary

- Backend Tests: `152 passed in 19.63s`
- Runner Tests: `18 passed in 0.46s`
- Total Tests: `170 passing tests`
- Alembic Head: `a1b2c3d4e5f6`
