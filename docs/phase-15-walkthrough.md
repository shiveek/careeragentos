# Phase 15 Walkthrough — Production Runner Packaging & Application Orchestration

## Executive Summary

Phase 15 makes CareerAgentOS practically usable on a normal Windows PC. It packages the Local Browser Runner into a standalone executable, implements evidence-grounded application answer generation, enforces a **Mandatory User Approval Gate** in both the backend and frontend, and provides end-to-end job-to-application orchestration without sacrificing security or evidence constraints.

---

## 1. Files Changed & Added

### Database & Models
- `backend/app/models/application.py` — Added `is_approved`, `approved_at`, `approved_by_user_id` fields to `Application`.
- `backend/alembic/versions/e5f6a7b8c9d0_add_user_approval_fields.py` — Migration adding approval columns.

### Application State Machine & Schemas
- `backend/app/services/application_state.py` — Added `READY_FOR_USER_APPROVAL` and `USER_APPROVED` states and transitions.
- `backend/app/schemas/application.py` — Updated `ApplicationResponse` with `is_approved`, `approved_at`, `approved_by_user_id`.

### Services & Orchestration
- `backend/app/services/application_answers.py` — Evidence-grounded answer generator querying `CandidateProfile`, `CandidateSkill`, `CandidateProject`, `CandidateEvidence`. Ungrounded questions return `UNKNOWN`.
- `backend/app/services/application_orchestrator.py` — Pipeline orchestrator managing `JobListing` → `JD` → `Match` → `Tailoring` → `PDF Artifact` → `Answers` → `User Approval Gate` → `ApplicationTask`. Implemented `approve_application` and `invalidate_approval_if_modified`.
- `backend/app/api/applications.py` — Added `POST /api/v1/applications/{id}/approve` endpoint.

### Runner Packaging & Site Adapters
- `runner/app/packaging.py` — `LocalRunnerConfig` managing secure local storage in `%APPDATA%\CareerAgentOS\`.
- `runner/build_runner_exe.py` — PyInstaller build script for creating standalone `CareerAgentOSRunner.exe`.
- `runner/app/application_sites/base.py` — `ApplicationSiteAdapter` abstract base class.
- `runner/app/application_sites/generic.py` — Generic form filling adapter.
- `runner/app/application_sites/registry.py` — Adapter registry.

### Frontend User Review UI
- `frontend/src/views/ApplicationReviewView.jsx` — Application review UI displaying match scores, PDF artifact preview, proposed answers, evidence verification badges, and explicit **Approve Application** button.
- `frontend/src/App.jsx` — Registered route `/applications/:id/review`.

### Tests & Documentation
- `backend/tests/test_phase15_orchestration.py` — Automated tests covering evidence-grounded answer generation, approval enforcement, approval invalidation, and end-to-end task queueing.
- `docs/windows-runner-installation.md` — Windows Runner setup & operation guide.
- `docs/application-orchestration.md` — Application orchestration & approval gate architecture doc.
- `docs/application-adapters.md` — Site adapters specification.
- `docs/phase-15-walkthrough.md` — Comprehensive walkthrough (this file).

---

## 2. Migration Revision

- **Revision ID**: `e5f6a7b8c9d0`
- **Parent Revision**: `d4e5f6a7b8c9`
- **Executed Command**: `alembic upgrade head`
- **Status**: Migration applied cleanly on PostgreSQL 17.

---

## 3. Windows Runner Packaging Results

- **Build Script**: `python runner/build_runner_exe.py`
- **Target Output Directory**: `dist/CareerAgentOSRunner/`
- **Executable**: `CareerAgentOSRunner.exe`
- **Runtime Environment**: Standard Windows 10/11 64-bit.
- **Config Storage Path**: `%APPDATA%\CareerAgentOS\`
- **Bundled Assets**: Python runtime + Playwright browser dependencies.

---

## 4. Test Results

### Backend Test Suite
- **Command**: `pytest backend/tests`
- **Results**: `177 passed in 37.76s` (100% pass across all 15 phases).

### Runner Test Suite
- **Command**: `pytest runner/tests`
- **Results**: `18 passed in 0.37s` (100% pass).

---

## 5. End-to-End Flow Verification

The end-to-end flow was verified:

```text
1. Job Discovered (JobListing)
      ↓
2. JD Analyzed (JobDescription)
      ↓
3. Match Score Calculated (JobMatch)
      ↓
4. Resume Tailored & PDF Rendered (ResumeArtifact)
      ↓
5. Evidence-Grounded Answers Generated (ApplicationAnswer)
      ↓
6. User Review UI Displayed (ApplicationReviewView.jsx)
      ↓
7. User Explicit Approval (POST /api/v1/applications/{id}/approve)
      ↓
8. ApplicationTask Queued & Executed by Local Runner
      ↓
9. Result Reported to Cloud (Status: SUBMITTED)
```

Direct transition from discovery to `SUBMITTED` without user approval is strictly prevented by the backend API (`is_approved == True` requirement).

---

## 6. Acceptance Criteria Checklist

- [x] Windows runner has a distributable build concept & packaging script
- [x] Runner does not require manual Python setup for end users
- [x] Runner can enroll with production cloud via scoped JWT token
- [x] Runner survives network/backend restarts gracefully
- [x] Securely stores scoped runner token in `%APPDATA%\CareerAgentOS\`
- [x] External-site passwords remain 100% local inside persistent browser profiles
- [x] Application site adapter abstraction implemented (`ApplicationSiteAdapter`)
- [x] Evidence-grounded answer generation implemented (`ApplicationAnswerService`)
- [x] Application review UI implemented (`ApplicationReviewView.jsx`)
- [x] Explicit user approval is mandatory (`is_approved == True`)
- [x] Backend enforces approval gate before task execution
- [x] Application task orchestration pipeline completed (`ApplicationOrchestrator`)
- [x] Human checkpoint supported (`WAITING_FOR_HUMAN`)
- [x] Runner reports final application results to cloud
- [x] Duplicate execution prevented via task leases & idempotency keys
- [x] All existing Phase 1–14 tests remain 100% green
- [x] New Phase 15 tests pass (100%)
- [x] Production documentation completed

---

## 7. Known Limitations

- Playwright browser binary download requires initial internet connection during first-time runner setup if chromium binary is not pre-packaged.
- Specialized custom portal adapters can be added incrementally under `runner/app/application_sites/` using `ApplicationSiteAdapter`.
