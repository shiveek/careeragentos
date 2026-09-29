# Phase 10 — Application Tracking & Execution Model Architecture

## System Overview

Phase 10 introduces the core data models, state machine, task execution queue, audit trail, answer store, readiness calculator, and API contracts required for application tracking in CareerAgentOS.

---

## Key Components

### 1. Application Database Model (`Application`)
Preserves application metadata, relationships to Job Description (`JobDescription`), Job Match (`JobMatch`), Resume Tailoring (`ResumeTailoringVersion`), and ATS PDF Artifact (`ResumeArtifact`). Also stores an immutable `snapshot` of the job at application creation time.

### 2. State Machine (`application_state.py`)
Provides strict lifecycle transition validation across controlled statuses:
- Flow: `DISCOVERED` $\rightarrow$ `MATCHED` $\rightarrow$ `READY` $\rightarrow$ `PREPARED` $\rightarrow$ `NEEDS_ACTION` $\rightarrow$ `SUBMITTED` $\rightarrow$ `ASSESSMENT` $\rightarrow$ `INTERVIEW` $\rightarrow$ `OFFER`
- Terminal States: `REJECTED`, `WITHDRAWN`, `CLOSED`

Invalid transitions (such as `OFFER -> MATCHED` or `REJECTED -> SUBMITTED`) are strictly rejected with HTTP 400 Bad Request.

### 3. Application Event Audit Trail (`ApplicationEvent`)
Immutable event log tracking every creation, status change, readiness check, task creation, and answer addition. Events are read-only and cannot be altered or deleted.

### 4. Application Answers Store (`ApplicationAnswer`)
Centralized candidate answers for application forms. Sensitive fields (work authorization, visa, disability, veteran status, legal declarations, salary expectations) are protected under the **Zero AI Fabrication** rule and must be explicitly candidate-supplied and verified.

### 5. Task Execution Queue (`ApplicationTask`)
Cloud task record queue for future local runner consumption. Supports task types (`PREPARE_APPLICATION`, `OPEN_APPLICATION`, `FILL_APPLICATION`, `UPLOAD_RESUME`, `SUBMIT_APPLICATION`, `CAPTURE_RESULT`) and statuses (`QUEUED`, `ASSIGNED`, `RUNNING`, `WAITING_FOR_HUMAN`, `COMPLETED`, `FAILED`, `CANCELLED`).

### 6. Readiness Engine (`prepare_application`)
Evaluates 5 critical requirements before application execution:
1. Candidate Knowledge Base Profile exists
2. Job Description exists
3. Job Match exists
4. Tailored Resume Version exists
5. Compiled ATS Resume PDF Artifact exists (`status == "COMPLETED"`)

### 7. Active Duplicate Application Prevention
Prevents creating duplicate active applications for the exact same company, role title, or job URL. Returns HTTP 409 Conflict when duplicate active applications are detected, while permitting different role applications at the same company.

---

## API Summary (`/api/v1/applications` & `/api/v1/application-tasks`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/applications` | Create application (checks ownership & duplicates) |
| `GET` | `/api/v1/applications` | List user's applications |
| `GET` | `/api/v1/applications/{id}` | Get application details |
| `PATCH` | `/api/v1/applications/{id}` | Update metadata fields |
| `POST` | `/api/v1/applications/{id}/prepare` | Calculate readiness & queue prepare task |
| `POST` | `/api/v1/applications/{id}/transition` | Perform valid state transition |
| `DELETE` | `/api/v1/applications/{id}` | Delete application |
| `GET` | `/api/v1/applications/{id}/events` | List immutable event audit trail |
| `POST` | `/api/v1/applications/{id}/answers` | Create application form answer |
| `GET` | `/api/v1/applications/{id}/answers` | List application form answers |
| `PATCH` | `/api/v1/applications/{id}/answers/{answer_id}` | Update application answer |
| `DELETE` | `/api/v1/applications/{id}/answers/{answer_id}` | Delete application answer |
| `GET` | `/api/v1/applications/{id}/tasks` | List tasks for application |
| `GET` | `/api/v1/application-tasks` | List user's tasks |
| `GET` | `/api/v1/application-tasks/{task_id}` | Get task details |
| `POST` | `/api/v1/application-tasks/{task_id}/cancel` | Cancel task |
