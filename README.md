# CareerAgentOS

AI-powered autonomous career agent OS.

## Vision

CareerAgentOS discovers relevant jobs, analyzes job descriptions, matches them against a verified candidate knowledge base, generates evidence-grounded tailored resumes, and tracks application outcomes.

---

## Current Status (Phase 12 Completed)

- **Phase 1-4**: FastAPI foundation, PostgreSQL database setup via Docker Compose, Redis cache/queue setup, Argon2 password hashing, JWT authentication, user registration, and Alembic migrations.
- **Phase 5 (Candidate Knowledge Base)**: Verified source-of-truth knowledge base for candidate profiles, skills, projects, and evidence layer.
- **Phase 6 (JD Analyzer)**: Structured, schema-validated Job Description information extraction via OpenAI structured outputs, AI provider abstraction (`AIProvider`), deterministic normalization, and `/api/v1/jd` endpoints.
- **Phase 7 (Semantic Job Match Engine)**: Transparent, evidence-grounded candidate-job compatibility engine featuring 6-component scoring weighting, skill alias matching, evidence mapping, database persistence (`JobMatch`), and `/api/v1/matches` endpoints.
- **Phase 8 (Evidence-Grounded Resume Agent)**: Master resume storage (`ResumeDocument`, `ResumeSection`, `ResumeClaim`), section parser (`ResumeParser`), claim validator (`ClaimValidator`), AI tailoring agent (`ResumeAgent`), immutability enforcement, `/api/v1/resumes`, and `/api/v1/resume-tailoring` endpoints.
- **Phase 9 (ATS Resume PDF Renderer)**: High-quality LaTeX document generator (`PDFRenderer`), ats_classic template, PDF/A-ready compilation, hash & size tracking, and `/api/v1/resume-artifacts` endpoints.
- **Phase 10 (Application Tracking & Execution Model)**: Application state machine, event audit trail (`ApplicationEvent`), form answers store (`ApplicationAnswer`), task execution queue (`ApplicationTask`), job snapshot preservation, duplicate detection, human checkpoints, and `/api/v1/applications` & `/api/v1/application-tasks` endpoints.
- **Phase 11 (Local Browser Runner)**: Lightweight desktop task execution worker (`runner/`), scoped authentication tokens, Playwright integration, website connector architecture (`MockJobSiteConnector`), human checkpoint detection, URL safety validator, `/api/v1/runners` & `/api/v1/runner/tasks` REST endpoints.
- **Phase 12 (Cloud ↔ Local Runner Integration)**: One-time enrollment code exchange, transactional task leases (`b2c3d4e5f6a7`), task lease renewal heartbeats, crash lease recovery, idempotent task result reporting, human checkpoint task resumption (`POST /resume`), network reconnection backoff, and 177 passing automated tests.

---

## Architecture Overview

```text
User
 ├── CandidateProfile
 │    ├── Skills
 │    ├── Projects
 │    └── Evidence (Verified Grounding Layer)
 ├── JobDescription (Structured JD Analyses)
 ├── JobMatch (Explainable Job Fit Scores & Evidence Mapping)
 ├── ResumeDocument (Master & Tailored Resumes)
 │    ├── ResumeSections (Header, Summary, Experience, Skills, Education)
 │    ├── ResumeClaims (Evidence Grounded & Verified Statements)
 │    └── ResumeTailoringVersions (Tailored Executions linked to JD & Match)
 ├── ResumeArtifacts (Compiled ATS PDF Documents)
 └── Applications (Application State Machine & Job Snapshot)
      ├── ApplicationEvents (Immutable Audit Trail)
      ├── ApplicationAnswers (Form Answers Store)
      └── ApplicationTasks (Local Runner Execution Queue)
```

- **Backend**: FastAPI (Python 3.13)
- **Database**: PostgreSQL 17 (via Docker Compose)
- **ORM & Migrations**: SQLAlchemy 2.x & Alembic (`fc7a467c85c8`)
- **Cache / Queue**: Redis 7 (via Docker Compose)
- **Auth**: Argon2 password hashing + JWT access tokens
- **AI Service**: OpenAI Python SDK (`client.beta.chat.completions.parse`) with injectable `MockAIProvider` for 100% offline testing
- **Match Engine**: 6-factor deterministic scoring, alias mapping, evidence linkage, and user-isolated `/api/v1/matches` routes
- **Resume Agent**: Deterministic section parsing, strict factual claim validation against candidate KB, master resume immutability, and tailoring versioning
- **PDF Renderer**: Real pdflatex integration with fallback mock rendering for offline environments
- **Application Tracking**: Controlled state machine, active duplicate application prevention, immutable audit event log, human checkpoint flags, and future local runner payload contract
- **Testing**: Pytest with HTTPX TestClient & SQLite/PostgreSQL fixtures (>140 tests passing)

---

## Key Product Rule: Evidence Grounding Principle

> [!IMPORTANT]
> **The AI must never invent qualifications.**
> Tailored resumes are strictly restricted to using information stored in the candidate knowledge base and master resume, especially verified evidence. Claims containing hallucinated technologies, exaggerated scale metrics, or unverified job titles are automatically rejected by `ClaimValidator`. Sensitive application form responses (work authorization, visa, disability, veteran status, legal declarations) require explicit candidate confirmation.

---

## Local Setup & Development

### 1. Prerequisites
- Docker & Docker Compose
- Python 3.11+ (virtual environment recommended)

### 2. Infrastructure Services (PostgreSQL 17 & Redis 7)
```powershell
docker-compose up -d
```

### 3. Backend Environment Setup
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Database Migrations
```powershell
alembic upgrade head
```

### 5. Backend Startup
```powershell
uvicorn app.main:app --reload --port 8000
```
- API Base URL: `http://localhost:8000`
- Swagger UI Documentation: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

### 6. Run Automated Tests
```powershell
pytest -v
```

---

## API Overview (`/api/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | API Root Status |
| `GET` | `/health` | Health Check Endpoint |
| `POST` | `/api/v1/users` | Register a new user |
| `POST` | `/api/v1/auth/token` | Obtain JWT access token |
| `GET` | `/api/v1/users/me` | Fetch authenticated user details |
| `POST` | `/api/v1/candidate-profile` | Create candidate profile |
| `GET` | `/api/v1/candidate-profile` | Get current user's profile |
| `PUT` | `/api/v1/candidate-profile` | Update profile details |
| `POST` | `/api/v1/candidate-profile/skills` | Add candidate skill |
| `GET` | `/api/v1/candidate-profile/skills` | List candidate skills |
| `PUT` | `/api/v1/candidate-profile/skills/{id}` | Update candidate skill |
| `DELETE` | `/api/v1/candidate-profile/skills/{id}` | Delete candidate skill |
| `POST` | `/api/v1/candidate-profile/projects` | Add candidate project |
| `GET` | `/api/v1/candidate-profile/projects` | List candidate projects |
| `PUT` | `/api/v1/candidate-profile/projects/{id}` | Update candidate project |
| `DELETE` | `/api/v1/candidate-profile/projects/{id}` | Delete candidate project |
| `POST` | `/api/v1/candidate-profile/evidence` | Add evidence record |
| `GET` | `/api/v1/candidate-profile/evidence` | List evidence records |
| `PUT` | `/api/v1/candidate-profile/evidence/{id}` | Update evidence record |
| `DELETE` | `/api/v1/candidate-profile/evidence/{id}` | Delete evidence record |
| `GET` | `/api/v1/candidate-profile/full` | Get full candidate knowledge base |
| `POST` | `/api/v1/jd/analyze` | Analyze raw job description & persist structured analysis |
| `GET` | `/api/v1/jd` | List user's analyzed job descriptions |
| `GET` | `/api/v1/jd/{analysis_id}` | Get single analyzed job description |
| `DELETE` | `/api/v1/jd/{analysis_id}` | Delete analyzed job description |
| `POST` | `/api/v1/matches/{job_description_id}` | Generate job match for job description |
| `POST` | `/api/v1/matches/{job_description_id}/refresh` | Refresh/recalculate job match |
| `GET` | `/api/v1/matches` | List user's job matches |
| `GET` | `/api/v1/matches/{match_id}` | Get single job match |
| `DELETE` | `/api/v1/matches/{match_id}` | Delete job match |
| `POST` | `/api/v1/resumes` | Create master or tailored resume document |
| `GET` | `/api/v1/resumes` | List user's resume documents |
| `GET` | `/api/v1/resumes/{resume_id}` | Get single resume document |
| `PUT` | `/api/v1/resumes/{resume_id}` | Update master resume document |
| `DELETE` | `/api/v1/resumes/{resume_id}` | Delete resume document |
| `POST` | `/api/v1/resumes/{resume_id}/parse` | Parse resume document into structured sections & claims |
| `POST` | `/api/v1/resume-tailoring/tailor` | Generate tailored resume version targeting a JD & match |
| `GET` | `/api/v1/resume-tailoring/{version_id}` | Get single tailored resume version |
| `GET` | `/api/v1/resume-tailoring` | List user's tailored resume versions |
| `DELETE` | `/api/v1/resume-tailoring/{version_id}` | Delete tailored resume version |
| `POST` | `/api/v1/resume-artifacts/render/{version_id}` | Render ATS PDF artifact for tailored resume |
| `GET` | `/api/v1/resume-artifacts` | List user's resume artifacts |
| `GET` | `/api/v1/resume-artifacts/{artifact_id}` | Get single resume artifact details |
| `GET` | `/api/v1/resume-artifacts/{artifact_id}/download` | Download PDF file |
| `DELETE` | `/api/v1/resume-artifacts/{artifact_id}` | Delete resume artifact |
| `POST` | `/api/v1/applications` | Create application (checks ownership & active duplicates) |
| `GET` | `/api/v1/applications` | List user's applications |
| `GET` | `/api/v1/applications/{id}` | Get single application with snapshot |
| `PATCH` | `/api/v1/applications/{id}` | Update metadata fields |
| `POST` | `/api/v1/applications/{id}/prepare` | Calculate application readiness & queue task |
| `POST` | `/api/v1/applications/{id}/transition` | Perform valid state machine transition |
| `DELETE` | `/api/v1/applications/{id}` | Delete application |
| `GET` | `/api/v1/applications/{id}/events` | List immutable event audit history |
| `POST` | `/api/v1/applications/{id}/answers` | Create application form answer |
| `GET` | `/api/v1/applications/{id}/answers` | List application form answers |
| `PATCH` | `/api/v1/applications/{id}/answers/{answer_id}` | Update application answer |
| `DELETE` | `/api/v1/applications/{id}/answers/{answer_id}` | Delete application answer |
| `GET` | `/api/v1/applications/{id}/tasks` | List tasks for application |
| `GET` | `/api/v1/application-tasks` | List user's tasks |
| `GET` | `/api/v1/application-tasks/{task_id}` | Get task details |
| `POST` | `/api/v1/application-tasks/{task_id}/cancel` | Cancel task |
| `POST` | `/api/v1/application-tasks/{task_id}/resume` | Resume task halted at WAITING_FOR_HUMAN |
| `POST` | `/api/v1/runners/enroll` | Generate one-time 15-min enrollment code |
| `POST` | `/api/v1/runners/exchange` | Exchange enrollment code for scoped runner token |
| `POST` | `/api/v1/runners/register` | Register new local runner instance & obtain scoped token |
| `GET` | `/api/v1/runners` | List user's registered runners |
| `GET` | `/api/v1/runners/{runner_id}` | Get single runner status |
| `POST` | `/api/v1/runners/{runner_id}/heartbeat` | Send runner online heartbeat |
| `POST` | `/api/v1/runners/{runner_id}/revoke` | Revoke local runner token |
| `POST` | `/api/v1/runner/tasks/claim` | Concurrency-safe transactional task claim for runner |
| `POST` | `/api/v1/runner/tasks/{task_id}/heartbeat` | Report active task execution heartbeat |
| `POST` | `/api/v1/runner/tasks/{task_id}/result` | Submit task result & trigger state machine transition |