# CareerAgentOS

AI-powered autonomous career agent OS.

## Vision

CareerAgentOS discovers relevant jobs, analyzes job descriptions, matches them against a verified candidate knowledge base, generates evidence-grounded tailored resumes, and tracks application outcomes.

---

## Current Status (Phase 13 Completed — Production Deployment Architecture)

- **Cloud Deployment**: React/Vite Frontend (Public HTTPS), FastAPI Backend (Public HTTPS), Managed PostgreSQL 17, Managed Redis 7, and Persistent Object Storage (`ArtifactStorage` abstraction supporting S3 & Local).
- **Local Browser Runner**: Desktop task worker (`runner/`) running on the candidate workstation PC. Communicates with Cloud API over HTTPS via scoped runner tokens (`X-Runner-Token`).
- **Phase 1–12 Completed**: User authentication (Argon2 + JWT), Candidate Knowledge Base, AI JD Analyzer, Semantic Job Fit Engine, Evidence-Grounded Resume Agent, ATS PDF Renderer, Application State Machine, Local Browser Automation Node (Playwright), and Concurrency-Safe Transactional Task Lease & Crash Recovery.
- **Verification Matrix**: 159 backend tests passing against PostgreSQL & Redis, 18 runner unit tests passing, Vite production build passing (`dist/`), GitHub Actions CI pipeline configured (`.github/workflows/ci.yml`).

---

## Production vs Local Architecture

```text
CLOUD INFRASTRUCTURE (Public HTTPS)
├── React Frontend (Public Web UI)
├── FastAPI Backend (Public REST API & Schema Validation)
├── Managed PostgreSQL 17 (Master Database Source of Truth)
├── Managed Redis 7 / Valkey (Task Queue & Lease Management)
└── Object Storage (AWS S3 / Cloudflare R2 Persistent Resume PDFs)

USER WORKSTATION PC (Local Execution Node)
└── Local Browser Runner (Playwright Worker)
     └── Enrolls via one-time code -> Receives scoped token -> Claims task leases over HTTPS
```

> [!IMPORTANT]
> **Safety & Scope Control Rules**:
> - The browser automation worker runs ONLY on your workstation PC.
> - CareerAgentOS does NOT run Playwright in the cloud.
> - Zero external job-site passwords are stored in CareerAgentOS.
> - Playwright pauses execution for CAPTCHAs, MFA prompts, and custom legal attestations (`WAITING_FOR_HUMAN`).

---

## Deployment & Setup

### 1. Cloud Backend Setup

Copy configuration and install dependencies:
```bash
cp backend/.env.example backend/.env
pip install -r backend/requirements.txt
```

Run database migrations:
```bash
python -m alembic -c backend/alembic.ini upgrade head
```

Launch FastAPI Production Server:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Frontend Production Setup

```bash
cd frontend
npm install
npm run build
```

### 3. Local Workstation Runner Setup

```bash
cd runner
pip install -r requirements.txt
playwright install chromium
python -m runner.app.main --enroll ENROLL-XXXXXX
python -m runner.app.main
```

---

## Automated Verification & Test Suite

Run backend test suite against PostgreSQL & Redis:
```bash
$env:DATABASE_URL="postgresql+psycopg://careeragent:careeragent_dev@127.0.0.1:5432/careeragentos"
$env:REDIS_URL="redis://127.0.0.1:6379/0"
$env:PYTHONPATH="backend"
python -m pytest backend/tests
```

Run local runner test suite:
```bash
$env:PYTHONPATH="runner"
python -m pytest runner/tests
```