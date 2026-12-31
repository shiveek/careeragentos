# CareerAgentOS — Complete QA Audit & Job-Readiness Assessment

**Audit Date:** 2026-12-31  
**Auditor Role:** Senior QA / Backend / Frontend / DevOps / Application Security Reviewer  
**Repository:** `c:\Users\DELL\OneDrive\Desktop\careeragentos`  
**Git HEAD:** `8748dd3` (`modified the changes of phase 12`) with uncommitted Phase 13–15 changes preserved (no commits or pushes made)

---

## 1. Executive Summary

CareerAgentOS has a strong backend foundation (FastAPI, SQLAlchemy 2.x, Alembic, Argon2 + JWT, evidence-grounded design, clean router/service separation, runner token leasing). However, **passing unit tests hid several serious P0/P1 defects** across storage security, API authorization, SSRF protection, frontend–backend API contracts, LaTeX PDF compilation, and evidence grounding.

During this audit we:
- Inspected backend, frontend, database models, Alembic migration chain, runner, Dockerfiles, CI pipeline, and documentation.
- Executed real baseline probes, live HTTP E2E + restart-persistence tests, and real MiKTeX `pdflatex` compilation tests.
- Fixed **12 safe, surgical P0/P1/P2 defects** across backend, LaTeX template, and frontend, and added **9 regression tests** in `backend/tests/test_qa_regressions.py`.
- Re-verified the full test suites:
  - **Backend (`pytest`):** **186 passed, 1 warning** (up from 177 baseline; uses in-memory SQLite + real local MiKTeX `pdflatex`).
  - **Runner (`pytest runner/tests`):** **18 passed**.
  - **Frontend (`npm run build`):** **PASS** (`dist/assets/index-DbAyCe_r.js`, 235.26 kB).
  - **Live HTTP E2E + Restart Persistence:** **18/18 checks executed** against disposable SQLite DB with real Uvicorn restart.

**Key honest limitations (untested in this environment):**
- **Docker / PostgreSQL 17 / Redis 7** were not running (Docker Desktop pipe unavailable), so live Postgres migrations, `FOR UPDATE SKIP LOCKED` concurrency, and Redis connectivity were **not** executed here.
- **`OPENAI_API_KEY`** is not configured in local `backend/.env`, so live OpenAI JD analysis and resume tailoring calls return `502 Bad Gateway` as expected.
- **Interactive Chrome browser testing** was blocked because Chrome remote debugging (`DevToolsActivePort`) is not enabled on this workstation.

**Final Verdict:** **`NOT READY – CRITICAL ISSUES REMAIN.`** (Details and score breakdown in Section 13.)

---

## 2. Project Architecture Discovered

```text
careeragentos/
├── backend/                     FastAPI REST API (/api/v1), SQLAlchemy 2.x, Alembic
│   ├── app/api/                 14 route modules (auth, users, candidate_profile, jd,
│   │                            matches, resumes, resume_tailoring, resume_artifacts,
│   │                            applications, application_tasks, runners, runner_tasks,
│   │                            job_discovery)
│   ├── app/models/              23 ORM tables across 9 model modules
│   ├── app/schemas/             Pydantic V2 request/response schemas
│   ├── app/services/            MatchEngine, skill_matching, ResumeAgent, ClaimValidator,
│   │                            PDFRenderer, ArtifactStorage, RunnerService, JobDiscovery,
│   │                            ApplicationOrchestrator, ApplicationAnswerService
│   ├── alembic/versions/        13 linear migrations (head: e5f6a7b8c9d0)
│   └── tests/                   13 test files (now 14 with test_qa_regressions.py)
├── frontend/                    React 18 + Vite 5 + React Router 6 + Lucide icons
│   └── src/views/               15 views (Dashboard, Profile, Jobs, Matches, Resumes,
│                                Applications, ApplicationReview, Runner, Settings,
│                                JobSources, SearchProfile, RecommendedJobs,
│                                DiscoveryActivity, Login, Register)
├── runner/                      Local Playwright automation worker + packaging scripts
│   ├── app/                     auth, browser, checkpoints, client, execution,
│   │                            packaging, task_worker, url_validator, application_sites/
│   └── tests/                   6 unit test modules (18 tests)
├── resume-engine/templates/     ats_classic/resume.tex (LaTeX ATS template)
├── .github/workflows/ci.yml     GitHub Actions CI (Postgres 17, Redis 7, runner, frontend)
└── docker-compose.yml           Local Postgres 17 + Redis 7 services
```

**Note on Documentation Drift:**
- `docs/phase-13-live-deployment-report.md` lists `https://app.careeragentos.com` and `https://api.careeragentos.com` as verified production targets; no hosting config (Render/Vercel/Terraform) exists in the repo and those URLs were not verified in this audit.
- `AGENTS.md` rules 15–17 still say not to implement browser automation, AI resume generation, or job scraping, reflecting Phase 1 guidance that predates Phases 7–15.

---

## 3. Backend Test Results

| Test Name | Expected Result | Actual Result | Status | Evidence / Explanation |
|---|---|---|---|---|
| Baseline Backend Pytest (sandbox) | All pass | 175 passed, 2 failed | FAIL (env) | 2 `pdflatex` tests failed solely because sandbox blocked `AppData\Roaming\MiKTeX`. |
| Baseline MiKTeX PDF Tests (unsandboxed) | 2 passed | 2 passed in 1.88s | PASS | Both passed on old fallback template (see Section 8). |
| Post-Fix Full Backend Suite (`pytest tests -q`) | All pass | **186 passed, 1 warning** in 19.96s | PASS | Includes 9 new QA regression tests + real `ats_classic/resume.tex` compilation. Warning: `StarletteDeprecationWarning` for `HTTP_422_UNPROCESSABLE_ENTITY` in `test_jd_analyzer.py`. |
| Runner Unit Suite (`pytest runner/tests`) | All pass | **18 passed** in 3.30s | PASS | Auth, checkpoint detection, config, execution, task worker, URL validation. |
| `GET /` | 200 JSON | `200 {'name': 'CareerAgentOS', 'status': 'running', 'version': '0.1.0', 'env': 'development'}` | PASS | Verified on live Uvicorn server (`127.0.0.1:8011`). |
| `GET /health` | 200 healthy | `200 {'status': 'healthy'}` | PASS | Verified on live Uvicorn server. |
| `GET /ready` | 200 ready (503 if degraded, no leaked errors) | `200 {'status': 'ready', 'database': 'connected', 'environment': 'development'}` | PASS (partial) | Fixed exception leak, `finally: db.close()`, and HTTP `503` on DB failure. Still does not check Redis. |
| Argon2 Password Hashing | `$argon2id$` hash, verify ok/bad | `$argon2id$v=...`, `verify_ok=True`, `verify_bad=False` | PASS | Uses `pwdlib.PasswordHash.recommended()`. |
| Expired / `alg=none` JWT Rejection | Returns `None` | Both returned `None` | PASS | PyJWT validates `exp` and enforces `algorithms=[settings.jwt_algorithm]`. |
| Uppercase Email Login | Case-insensitive match (expected UX) | `HTTP 401` | FAIL (P3) | `auth.py` and `users.py` compare `User.email` case-sensitively. |
| Live `POST /api/v1/jd/analyze` (no `OPENAI_API_KEY`) | Clear 502 error | `502 AI service authentication failed. Please check backend server configuration.` | PASS | Fails safely without leaking stack trace. |
| Unauthenticated `GET /api/v1/users/me` | 401 Unauthorized | `401` | PASS | Verified live. |
| Invalid login `POST /api/v1/auth/token` | 401 Unauthorized | `401` | PASS | Verified live. |
| `LocalArtifactStorage` Traversal | Block `../`, `/etc/passwd` | Baseline escaped `td` (`\\etc\passwd`); Post-fix raises `ValueError` | PASS (after fix) | Regression test `test_storage_blocks_path_traversal`. |
| `S3ArtifactStorage` Config Mapping | Respect `ARTIFACT_STORAGE_BACKEND=s3` & `S3_*` | Baseline returned `LocalArtifactStorage` & `s3.access_key=None`; Post-fix respects properties | PASS (after fix) | Regression test `test_storage_respects_s3_env_aliases`. `boto3` is still missing from `requirements.txt`. |
| Redis Connectivity & Failure Handling | Tested against Redis 7 | Not testable | NOT TESTED | Redis not running locally. |

---

## 4. Frontend Test Results

| Test Name | Expected Result | Actual Result | Status | Evidence / Explanation |
|---|---|---|---|---|
| Production Build (`npm run build`) | Clean Vite bundle | `dist/assets/index-DbAyCe_r.js` (235.26 kB), built in 47.38s | PASS | Zero build errors. |
| Live Chrome UI / Console / Mobile Audit | Execute Workflows A–D & 375px viewport | Blocked | NOT TESTED | `DevToolsActivePort` missing in Chrome User Data directory. |
| API Contract: `analyzeJob` | `201` / `502` (valid payload) | Baseline: `422` (`{raw_text, source_url}` vs `{description}`) | PASS (fixed) | Updated `client.js` & `JobsView.jsx` to send `{description}`. |
| API Contract: `computeMatch` | `201` | Baseline: `404` (`/api/v1/matches/compute/{id}`) | PASS (fixed) | Updated to `POST /api/v1/matches/{jdId}`. |
| API Contract: `tailorResume` | `201` | Baseline: `405` (`/api/v1/resume-tailoring/tailor`) | PASS (fixed) | Updated to `POST /api/v1/resume-tailoring` with `match_id`. |
| API Contract: `enrollRunner` | `201` | Baseline: `422` (`{device_label}` vs `{name}`) | PASS (fixed) | Updated to `{name}`. |
| API Contract: `revokeRunner` | `200` | Baseline: `405` (`DELETE /api/v1/runners/{id}`) | PASS (fixed) | Updated to `POST /api/v1/runners/{id}/revoke`. |
| API Contract: `updateCandidateProfile` (2nd save) | `200` | Baseline: `409 Conflict` (always `POST`) | PASS (fixed) | `ProfileView.jsx` tracks `hasProfile` and sends `PUT` on updates. |
| Error Message Formatting (422 array) | Readable text | Baseline: `[object Object]` | PASS (fixed) | `ApiClient.request` formats FastAPI array `detail`. |
| PDF Download Buttons | Authenticated blob download | Baseline: relative `<a href="/api/v1/...">` (no JWT, hits Vite 5173) | PASS (fixed) | Added `ApiClient.downloadArtifact()` across `JobsView`, `ResumesView`, `ApplicationReviewView`. |
| `RunnerView` Heartbeat Timestamp | Show timestamp | Baseline: `r.last_heartbeat_at` (always `Never`) | PASS (fixed) | Changed to `r.last_seen_at`. |
| `ApplicationReviewView` Fit Score | Show real score or `N/A` | Baseline: hardcoded fallback `'85%'` | PASS (fixed) | Changed to `N/A` when missing. |
| Master Resume / Skills / Projects / Evidence UI | Full CRUD in UI | **Not implemented** | FAIL (P1) | Users cannot add Skills, Projects, Evidence, or Master Resume from UI (blocks demo workflow). |
| Mobile Responsiveness (`@media` queries) | Usable at 375px | **0 `@media` queries in `index.css`** | FAIL (P2) | Fixed 260px sidebar with `margin-left: 260px` breaks narrow screens. |
| `Navigation.jsx` Link to `/settings` | Link visible | Missing link | FAIL (P3) | `/settings` route exists in `App.jsx` but isn't in sidebar. |
| `ApplicationsView.jsx` Link to `/applications/:id/review` | Review button visible | Missing link + uses wrong `source_url` / missing `match_score`, `latest_task_id` fields | FAIL (P2) | Schema mismatch with `ApplicationResponse`. |
| `MatchesView.jsx` Details | Show role title, matched/missing skills, evidence | Shows `'Job Requirements Match'` for every row; omits skill breakdown | FAIL (P2) | `JobMatchResponse` has no `role_title` field. |

---

## 5. Database Test Results

| Test Name | Expected Result | Actual Result | Status | Evidence / Explanation |
|---|---|---|---|---|
| ORM Table Creation (`Base.metadata.create_all`) | All tables created | **23 tables** created cleanly in SQLite | PASS | Verified via `sqlalchemy.inspect`. |
| Alembic Migration Chain (`alembic heads` / `history`) | Single linear head | Single head `e5f6a7b8c9d0` (13 revisions, no branches) | PASS | `22edbf80b74d` → `a8ba4b49ce3d` (empty no-op migration) → ... → `e5f6a7b8c9d0`. |
| Alembic `upgrade head` on SQLite | Upgrade succeeds | `TypeError: Connection() got an unexpected keyword argument 'connect_timeout'` | FAIL (P3) | `backend/alembic/env.py` passes Postgres-specific `connect_timeout: 5` unconditionally. |
| Live PostgreSQL 17 Migration & `SKIP LOCKED` | Upgrade + concurrency pass | Not testable | NOT TESTED | Docker Desktop engine not running locally. |
| Foreign Keys & Unique Constraints | Integrity enforced | All 22 non-user tables have FKs; **0 named unique constraints** reported on SQLite inspection for `applications`, `job_matches`, `resume_tailoring_versions` | PASS (partial) | Note: uniqueness is checked mostly in application code (`create_job_match`, `ApplicationService`); DB-level unique constraints should be verified/added for race-condition protection on Postgres. |
| Post-Restart Persistence | Records survive restart | Profile, skills, and master resume persisted across Uvicorn kill + restart | PASS | Verified in `qa_live_e2e.py` (checks #16–18). |

---

## 6. AI & Job-Matching Engine Results

Tested deterministically via `qa_probe.py` against `MatchEngine` and `skill_matching.py`:

| Scenario / Test | Expected | Actual (Baseline) | Status | Evidence |
|---|---|---|---|---|
| Strong Match (Python, FastAPI, PostgreSQL, Git, Austin) | High score, 0 missing | `overall=98.2`, `req=100`, `pref=100`, `ev=82.5`, `miss_req=[]` | PASS | Consistent & meaningful. |
| Partial Match (2/4 req, 1/2 pref, NY on-site) | Mid score, missing listed | `overall=65.2`, `req=50`, `pref=50`, `miss_req=['Kubernetes', 'AWS']` | PASS | Clear gap reporting. |
| Poor Match (iOS Swift/Xcode, Tokyo) | Low score | `overall=30.0`, `req=0`, `pref=0`, `edu=100(aligned)` | PASS (caveat) | `edu=100` purely because `graduation_year` is set. |
| No Matching Skills (Civil Engineer, AutoCAD, PhD) | Very low score, role/edu not aligned | `overall=35.0`, `req=0`, `role=100.0(aligned)`, `edu=100.0(aligned)` | FAIL (P2) | `'Engineer'` word overlap gave `role=100%`; `graduation_year` gave `edu=100%` against PhD requirement. |
| Empty / Missing JD Requirements | Low/neutral or `insufficient_data` | **`overall=77.5`**, `req=100.0`, `pref=100.0` | FAIL (P2) | Empty skill lists default to `100.0` score. |
| Irrelevant JD ("Head Barista", Remote, no skills) | Low score | **`overall=82.5`**, `req=100.0`, `pref=100.0`, `loc=100.0` | FAIL (P2) | Software Engineer matches Barista at 82.5%! |
| Alias Matching (`py`, `Postgres`, `k8s`) | `True` | All `True` | PASS | Verified. |
| Distinct Tech Pairs (`Java`/`JavaScript`, `React`/`React Native`) | `False` | Both `False` | PASS | Verified. |
| False-Positive Substring Matches (`C`/`CSS`, `C`/`Docker`, `R`/`React`, `Go`/`Django`, `Go`/`MongoDB`, `SQL`/`NoSQL`) | All `False` | Baseline: **ALL `True`**; Post-fix: **ALL `False`** | PASS (after fix) | Fixed with word-boundary regex in `skill_matching.py`; covered by `test_skill_matching_word_boundaries`. |
| `GET /api/v1/job-recommendations` Skill Lists | Real matched/missing/evidenced skills | Baseline: always `[]` (wrong attrs); Post-fix: `['Python']`, `['Docker']`, `['Python']` | PASS (after fix) | Regression test `test_job_recommendations_populate_real_skills`. |

---

## 7. Resume Agent & Claim Validator Results

| Test Name | Expected Result | Actual Result | Status | Evidence |
|---|---|---|---|---|
| Valid Python claim | ACCEPTED | ACCEPTED | PASS | `qa_probe.py` Section 7. |
| False positive: `'go'` in `'good'` / `'Google'` | ACCEPTED | **REJECTED** | FAIL (P2) | `claim_validator.py` uses substring check `if tech in claim_text_lower:`. |
| False positive: `'java'` in `'JavaScript'` | ACCEPTED | **REJECTED** | FAIL (P2) | Same substring bug. |
| Hallucinated Docker / `'millions'` / `'Principal Engineer'` | REJECTED | REJECTED | PASS | Caught by checklist/regex. |
| Hallucinated `'React and TypeScript'` | REJECTED | **ACCEPTED** | FAIL (P2) | Not in hardcoded 14-tech `common_tech_checklist`. |
| Hallucinated percentage (`'87%'`) | REJECTED | **ACCEPTED** | FAIL (P2) | `metric_regex` omits arbitrary percentages. |
| `rewritten_summary` & `selected_skills` validation | Reject unsupported Kubernetes/AWS | **NOT VALIDATED** (`True`, `True`) | FAIL (P2) | `ClaimValidator` only validates `rewritten_bullets`. |
| `ApplicationOrchestrator` Pipeline | Uses real AI + ClaimValidator + real PDF | Uses `MockAIProvider()`, hardcoded summary string, `mock_output=True` | FAIL (P1) | Phase 15 orchestrator is a stubbed pipeline; also has `UnboundLocalError` risk on `profile` if `match` exists without `artifact`. |
| `ApplicationAnswerService` Identity Grounding | Real user name/email; `UNKNOWN` if missing | Baseline returned `profile.headline`, hardcoded `'candidate@example.com'`, and marked `'Not provided'` phone as `verified=True`. Post-fix uses `User.full_name`/`User.email` and marks missing fields `verified=False` | PASS (after fix) | Covered by `test_application_answers_use_real_user_identity_without_fabrication`. |
| Resume Tailoring Version Numbering | `max(version) + 1` | Uses `count() + 1` | FAIL (P3) | Deleting an earlier version can produce duplicate version numbers. |

---

## 8. PDF Generation Results

| Test Name | Expected Result | Actual Result | Status | Evidence |
|---|---|---|---|---|
| Template Path Resolution | Finds repo-root `resume-engine/templates/ats_classic/resume.tex` | Baseline looked in `backend/resume-engine/...` (`exists=False`); Post-fix uses `parents[3]` (`exists=True`) | PASS (after fix) | Regression test `test_ats_classic_template_path_and_utf8_package`. |
| Real `ats_classic/resume.tex` Compilation | Compiles cleanly in <5s | Baseline: invalid `\usepackage[utf8]{utf8}` + missing `kvdefinekeys.sty`/`hycolor.sty` → **30s timeout**. Post-fix: portable core LaTeX template compiles cleanly | PASS (after fix) | `test_real_pdflatex_compilation_integration` + `test_api_render_pdf_flow` both pass! |
| Text Extraction & Special Chars (`Jose_Garcia_ML_Engineer_NLP.pdf`) | All fields intact, no `mailto:` leak | 54,875 bytes, 1 page; `HAS_MAILTO_LEAK=False`, `HAS_EMAIL=True`, `HAS_JOSE=True`, `HAS_ACME=True`, `HAS_100=True`, `HAS_HASH=True`, `HAS_EDU=True` | PASS | Extracted snippet: `'José García\njose@example.com·+1-555-0100·Austin, TX\nSUMMARY\nBuilt café engine...'`. |
| ASCII Filename Sanitization | Safe ASCII HTTP header | `José García` / `ML Engineer — NLP` → `Jose_Garcia_ML_Engineer_NLP.pdf` | PASS (after fix) | Prevents `latin-1` `Content-Disposition` encoding errors. |
| Empty Education Grounding | No invented degree | Baseline fabricated `University / B.S. Computer Science / 2018 - 2022`; Post-fix returns `[]` | PASS (after fix) | Covered by `test_pdf_no_fabricated_education_and_ascii_filename`. |
| `pdflatex` Hardening | Disable shell escape | Added `-no-shell-escape` flag | PASS (after fix) | Prevents LaTeX command execution. |
| `mock_output=True` PDF Validity | Valid readable PDF | `pypdf.PdfReader` throws `PdfStreamError: Stream has ended unexpectedly` (`EOF marker not found`) | FAIL (P2) | Fallback mock PDF writes raw text + 500 `x` bytes without xref/trailer/EOF. |
| Docker `pdflatex` Availability | TeX Live installed | **Not installed in `backend/Dockerfile`** | FAIL (P1) | Production container silently falls back to unreadable mock PDFs! |
| Artifact Storage Key Collisions | Unique key per artifact | `f"{user_id}/{file_name}"` overwrites prior PDFs for same role | FAIL (P2) | Should include artifact/tailoring ID. |

---

## 9. End-to-End Workflow Results

| Workflow | Mode | Status | Summary |
|---|---|---|---|
| **A: New user** (Register → Login → Profile Create/Update → Skill → Master Resume) | Live HTTP (`127.0.0.1:8011`) | PASS | `201` → `200` → `201` → `200 (PUT)` → `201` → `201` (3 parsed sections). |
| **B: Job matching** (Analyze JD → Match → Recommendations) | Automated Pytest + Probes | PARTIAL | Unit/API flow passes with mocked AI; live `/api/v1/jd/analyze` returns `502` without `OPENAI_API_KEY`. |
| **C: Resume generation** (Tailor → Render real ATS PDF → Extract text) | Automated Pytest + MiKTeX | PASS (API) / BLOCKED (UI) | Real `pdflatex` ATS PDF compiles and passes `pypdf` extraction; UI lacks Master Resume creation screen. |
| **D: Security** (Unauth, bad login, expired/none JWT, IDOR, traversal, SSRF) | Live HTTP + Pytest | PASS (after fixes) | All tested probes now properly return `401` / `404` / `ValueError` / `False`. |
| **E: Reliability** (Kill & restart Uvicorn, verify persistence) | Live HTTP (`qa_live_e2e.py`) | PASS | Profile (`Backend Engineer II`), skill (`Python`), and master resume (`1`) persisted after restart. |
| **Interactive Browser E2E** (Desktop + Mobile UI clicks) | Chrome DevTools | NOT TESTED | Blocked by missing `DevToolsActivePort` (Chrome remote debugging disabled). |

---

## 10. Security Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| SEC-01 | **P0** | `LocalArtifactStorage._full_path` allowed path traversal (`../../etc/passwd` → `\etc\passwd` outside `base_dir` on Windows). | **FIXED** (strict `Path.resolve().is_relative_to(base_path)` + absolute prefix check) |
| SEC-02 | **P1** | IDOR in `POST /api/v1/job-schedules`: User 2 could attach a schedule to User 1's `JobSource` (`HTTP 201`). | **FIXED** (ownership check returns `404`) |
| SEC-03 | **P1** | SSRF in `GenericJSONConnector` and `RSSConnector`: user-supplied URLs fetched with no scheme/IP validation. | **FIXED** (`is_safe_external_url()` blocks non-HTTP(S), loopback, private, link-local, reserved IPs) |
| SEC-04 | **P1** | `pdflatex` invoked without `-no-shell-escape`. | **FIXED** (added `-no-shell-escape`) |
| SEC-05 | **P2** | `GET /ready` returned raw DB exception string and HTTP `200` when degraded. | **FIXED** (generic `"unavailable"`, HTTP `503`, `finally: db.close()`) |
| SEC-06 | **P2** | Local `backend/.env` uses a placeholder `JWT_SECRET_KEY`; no startup length/entropy check exists in `config.py`. | **OPEN** (user must rotate secret before deployment) |
| SEC-07 | **P2** | `CORSMiddleware` uses `allow_methods=["*"]`, `allow_headers=["*"]` with `allow_credentials=True`. | **OPEN** |
| SEC-08 | **P2** | No logout/token revocation list, no rate limiting on `/api/v1/auth/token` or `/api/v1/users`. | **OPEN** |
| SEC-09 | **P2** | `RSSConnector` parses external XML with stdlib `xml.etree.ElementTree` (consider `defusedxml`). | **OPEN** |
| SEC-10 | **P2** | `RunnerService.heartbeat_task` and `submit_task_result` do not verify `task.assigned_runner_id == runner.id`. | **OPEN** |
| SEC-11 | **P3** | `is_safe_external_url` is vulnerable to DNS rebinding (checks DNS before `httpx` fetches). | **OPEN** |

*Zero actual secrets or credentials from `.env` are displayed in this report.*

---

## 11. Deployment Readiness

| Item | Status | Notes |
|---|---|---|
| `docker-compose.yml` (Postgres 17 + Redis 7) | GOOD | Clean local dev config. |
| `backend/Dockerfile` | **FAIL (P1)** | Missing `texlive` / `pdflatex` (causes silent fallback to corrupt mock PDFs). |
| `backend/requirements.txt` | **FAIL (P1)** | Missing `boto3` (required for `S3ArtifactStorage`) and `python-multipart` if file upload is added. |
| `.env.example` / `backend/.env.example` | GOOD (fixed in code) | `storage.py` now actually honors `ARTIFACT_STORAGE_BACKEND` and `S3_*` variables. |
| `.github/workflows/ci.yml` | GOOD | Runs backend tests against real Postgres 17 + Redis 7, runner tests, and Vite build. |
| Cloud Hosting Config (`render.yaml` / `vercel.json`) | MISSING | No IaC or deployment manifest exists in the repository. |
| Health / Readiness Endpoints | GOOD | `/`, `/health`, `/ready` present (`/ready` should also probe Redis). |
| Production Startup Command | GOOD | `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`. |

---

## 12. Bugs Discovered (Prioritized)

- **P0 (Critical):** `SEC-01` `LocalArtifactStorage` path traversal *(FIXED)*.
- **P1 (High):**
  - `FE-01` Broken frontend–backend API contracts (`analyzeJob`, `computeMatch`, `tailorResume`, `enrollRunner`, `revokeRunner`, `updateCandidateProfile`, unauthenticated PDF downloads) *(FIXED)*.
  - `SEC-02` Cross-user IDOR in `POST /api/v1/job-schedules` *(FIXED)*.
  - `SEC-03` SSRF in `generic_json.py` & `rss.py` *(FIXED)*.
  - `PDF-01` Broken `ats_classic/resume.tex` (`\usepackage[utf8]{utf8}` + missing packages hanging MiKTeX) & wrong `parents[2]` lookup path *(FIXED)*.
  - `STOR-01` `storage.py` ignored `ARTIFACT_STORAGE_BACKEND` and `S3_*` env vars *(FIXED)*.
  - `DEP-01` `backend/Dockerfile` missing TeX Live (`pdflatex`) *(OPEN — architectural/image size choice)*.
  - `DEP-02` `backend/requirements.txt` missing `boto3` *(OPEN)*.
  - `UI-01` No UI for Master Resume creation/upload or Candidate Skills/Projects/Evidence CRUD *(OPEN — new feature needed)*.
  - `ORCH-01` `ApplicationOrchestrator` uses `MockAIProvider`, hardcoded tailoring, `mock_output=True`, and has an `UnboundLocalError` risk on `profile` *(OPEN)*.
- **P2 (Medium):**
  - `SM-01` Naive substring skill matching (`C`/`CSS`, `R`/`React`, `Go`/`Django`, `SQL`/`NoSQL`) *(FIXED)*.
  - `ANS-01` `ApplicationAnswerService` returned `headline` as name & hardcoded `candidate@example.com` *(FIXED)*.
  - `PDF-02` Fabricated fallback education & Unicode filename header risk *(FIXED)*.
  - `PDF-03` `mock_output=True` writes unreadable PDF bytes (`PdfStreamError`) *(OPEN)*.
  - `MATCH-01` Empty/irrelevant JDs score 77.5–82.5; word-overlap role matching & graduation-year-only education alignment *(OPEN)*.
  - `CV-01` `ClaimValidator` substring false positives (`go`/`good`, `java`/`JavaScript`), unvalidated `rewritten_summary`/`selected_skills`, missing percentage regex *(OPEN)*.
  - `UI-02` Zero mobile `@media` queries in `frontend/src/index.css` *(OPEN)*.
  - `UI-03` `MatchesView`, `ApplicationsView`, `DashboardView` reference missing/wrong fields (`role_title`, `source_url`, `match_score`, `latest_task_id`) *(OPEN)*.
  - `STOR-02` PDF `object_key` collides when rendering two resumes for the same role *(OPEN)*.
  - `SEC-05` `/ready` leaked raw DB errors and returned HTTP `200` when unhealthy *(FIXED)*.
  - `SEC-06`–`SEC-10` Secret validation, CORS wildcard, rate limiting, `defusedxml`, runner task ownership *(OPEN)*.
- **P3 (Low):**
  - Case-sensitive email login/registration.
  - `resume_tailoring.py` uses `count() + 1` instead of `max(version) + 1`.
  - `backend/alembic/env.py` passes Postgres-only `connect_timeout` unconditionally.
  - `Navigation.jsx` missing link to `/settings`.
  - `StarletteDeprecationWarning` for `HTTP_422_UNPROCESSABLE_ENTITY` in `test_jd_analyzer.py`.
  - Unused empty migration `a8ba4b49ce3d_create_users_table.py`.

---

## 13. Fixes Implemented (All Uncommitted, Verified)

| File | Root Cause & Fix |
|---|---|
| `backend/app/services/storage.py` | Enforced strict `Path.resolve().is_relative_to(base_path)` + absolute prefix check; switched `get_storage()` and `S3ArtifactStorage` to `settings.storage_provider` and `settings.s3_*` properties. |
| `backend/app/api/job_discovery.py` | Added ownership verification on `payload.source_id` in `create_job_schedule`; mapped real `JobMatch` columns in `get_job_recommendations`. |
| `backend/app/services/job_sources/base.py`, `generic_json.py`, `rss.py` | Added `is_safe_external_url()` SSRF guard blocking non-HTTP(S) and internal/private IPs before `httpx.get()`. |
| `resume-engine/templates/ats_classic/resume.tex` | Fixed invalid `\usepackage[utf8]{utf8}` → `inputenc` + `T1 fontenc`; made template core-LaTeX portable with `\providecommand{\href}[2]{#2}` (eliminates hangs and `mailto:` duplication). |
| `backend/app/services/pdf_renderer.py` | Fixed `project_root` (`parents[2]` → `parents[3]`); removed fabricated `"University / B.S. CS"` education fallback; ASCII-normalized filenames; added `-no-shell-escape`; closed file handles with `with open(...)`; upgraded fallback template. |
| `backend/app/main.py` | Hardened `/ready` (no exception leak, `finally: db.close()`, HTTP `503` when DB unavailable). |
| `backend/app/services/skill_matching.py` | Replaced naive substring check with word-boundary token matching (fixes `C`/`CSS`, `R`/`React`, `Go`/`Django`, `SQL`/`NoSQL`). |
| `backend/app/services/application_answers.py` | Pulled real `User.full_name` and `User.email`; stopped marking missing phone/location as `verified=True`. |
| `frontend/src/api/client.js` | Fixed `updateCandidateProfile` (`PUT`/`POST`), `analyzeJob` (`{description}`), `computeMatch` URL, `tailorResume` URL + `match_id`, `enrollRunner` (`{name}`), `revokeRunner` (`POST /revoke`), 422 array error formatting; added `createResume()` and authenticated `downloadArtifact()`. |
| `frontend/src/views/ProfileView.jsx`, `JobsView.jsx`, `ResumesView.jsx`, `ApplicationReviewView.jsx`, `RunnerView.jsx` | Wired updated API client methods, authenticated PDF download buttons, `last_seen_at`, removed fabricated `'85%'` score fallback. |
| `backend/tests/test_qa_regressions.py` | Added 9 focused regression tests covering storage, IDOR, SSRF, skill boundaries, PDF grounding/template/filename, answers, and recommendations. |

---

## 14. Exact Commands Used to Test

```powershell
# Backend full test suite (unsandboxed so MiKTeX can access AppData\Roaming\MiKTeX)
cd backend; ..\.venv\Scripts\python.exe -m pytest tests -q

# Runner unit tests
$env:PYTHONPATH="runner"; .\.venv\Scripts\python.exe -m pytest runner\tests -q

# Frontend production build
cd frontend; npm run build

# Alembic migration head & history check
cd backend; ..\.venv\Scripts\python.exe -m alembic heads; ..\.venv\Scripts\python.exe -m alembic history --verbose

# Live QA probe & E2E restart persistence scripts (stored in conversation scratch dir)
.\.venv\Scripts\python.exe "C:\Users\DELL\.gemini\antigravity\brain\0936e9db-9f2d-4e4b-9b88-bc0651615990\scratch\qa_probe.py"
.\.venv\Scripts\python.exe "C:\Users\DELL\.gemini\antigravity\brain\0936e9db-9f2d-4e4b-9b88-bc0651615990\scratch\qa_live_e2e.py"
```

---

## 15. Readiness Scores & Final Verdict

| Category | Score (/100) | Justification |
|---|---:|---|
| Functionality | 62 | Backend APIs solid; UI lacks Master Resume & Skills/Projects/Evidence CRUD; `ApplicationOrchestrator` is stubbed. |
| Backend Quality | 82 | Clean FastAPI/SQLAlchemy 2.x/service separation; 186/186 tests pass; minor debt remains in `/ready` Redis check, `count()+1`, email casing. |
| Frontend Quality | 52 | API contracts fixed and builds cleanly, but lacks mobile responsiveness, core CRUD screens, and complete `Matches`/`Applications` fields. |
| AI & Matching Reliability | 58 | Word-boundary matching fixed & alias/distinct pairs strong, but empty/irrelevant JDs score 77.5–82.5, role/edu matching too permissive, live OpenAI untested (no key). |
| Resume Generation | 60 | Strong prompting design, but `ClaimValidator` misses summary/skills/percentages and has substring false positives; orchestrator uses mock AI. |
| PDF Generation | 78 | Real portable `ats_classic` LaTeX template compiles cleanly and extracts UTF-8 accurately; `mock_output` is still invalid PDF and Dockerfile lacks TeX Live. |
| Security | 76 | Path traversal, IDOR, SSRF, `-no-shell-escape`, and `/ready` leak all fixed; CORS wildcards, rate limiting, secret entropy check, and runner task ownership remain open. |
| Testing | 78 | Strong automated suite (186 backend + 18 runner + 9 new regressions); lacks live Postgres/Redis run here and live Playwright/browser E2E. |
| Deployment | 50 | Good CI workflow and Compose file, but `Dockerfile` lacks `pdflatex`, `requirements.txt` lacks `boto3`, no cloud IaC, local `.env` has placeholder JWT secret. |
| Documentation | 64 | Thorough phase docs, but `phase-13-live-deployment-report.md` overstates live endpoints and `AGENTS.md` conflicts with Phases 7–15 scope. |
| **Overall Weighted Readiness** | **66 / 100** | Solid portfolio-grade backend engineering foundation; needs targeted frontend, Dockerfile, and matching/validator hardening before demo or deployment. |

### Final Status

> **NOT READY – CRITICAL ISSUES REMAIN.**

**Why this status (and how the three verdicts differ):**
- **`READY FOR DEPLOYMENT`** requires production-ready packaging (`boto3` and `pdflatex` in Docker), rotated secrets, hardened CORS/rate limiting, verified Postgres/Redis runs, and real AI/orchestration wiring.
- **`READY FOR PROFESSIONAL DEMO`** requires an end-to-end click-through in a live browser covering Profile → Skills → Master Resume → Analyze JD → Match → Tailor → Download PDF with zero stubs/errors and clean desktop/mobile UI.
- **`NOT READY – CRITICAL ISSUES REMAIN.`** applies today because (1) the frontend still has no UI to create a Master Resume or Skills/Projects/Evidence, (2) `backend/Dockerfile` omits `pdflatex` and `requirements.txt` omits `boto3` (causing silent fallback to unreadable mock PDFs and ephemeral disk in production), (3) `ApplicationOrchestrator` is stubbed with `MockAIProvider`, and (4) live PostgreSQL/Redis, OpenAI, and Chrome browser UI flows could not yet be verified in this environment.

### Recommended Next Steps to Reach `READY FOR PROFESSIONAL DEMO`
1. Add UI sections in `ProfileView.jsx` (or dedicated tab) for **Skills, Projects, Evidence**, and **Master Resume creation/upload** (`ApiClient.createResume` is already wired).
2. Add `boto3` to `backend/requirements.txt` and `texlive-latex-base` + `texlive-fonts-recommended` to `backend/Dockerfile` (and make `mock_output=True` emit a valid minimal PDF with `xref`/trailer/`%%EOF`).
3. Fix `MatchEngine` empty-JD scoring (neutral/zero or `insufficient_data` instead of `100.0`) and `ClaimValidator` word-boundary + `rewritten_summary`/`selected_skills` validation.
4. Set a real `JWT_SECRET_KEY` and `OPENAI_API_KEY` in local `.env`, start Docker Desktop (`docker compose up -d`), run `alembic upgrade head`, and perform a full Chrome click-through (including 375px mobile CSS `@media` rules).
