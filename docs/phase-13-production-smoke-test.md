# Phase 13 — Production Smoke Test & Verification Matrix

## End-to-End Execution Sequence

```text
Frontend loads (HTTPS)
      ↓
Candidate Login (/api/v1/auth/token)
      ↓
Authenticated API Request (/api/v1/users/me)
      ↓
PostgreSQL Persistence (User, Profile, JobDescription, Application)
      ↓
Redis Connectivity (Task leases & Heartbeats)
      ↓
Create/Analyze Job Description (/api/v1/jd/analyze)
      ↓
Score Candidate Fit (/api/v1/matches/compute/{jd_id})
      ↓
Tailor Resume (/api/v1/resume-tailoring/tailor)
      ↓
Render ATS PDF Artifact (/api/v1/resume-artifacts/render/{id})
      ↓
Store PDF in S3/Local Artifact Storage (ArtifactStorage abstraction)
      ↓
Download PDF (/api/v1/resume-artifacts/{id}/download)
      ↓
Create Application (/api/v1/applications)
      ↓
Prepare Runner Task (/api/v1/applications/{id}/prepare)
      ↓
Local Runner Connects via Scoped Token (X-Runner-Token)
      ↓
Runner Claims Task (/api/v1/runner/tasks/claim)
      ↓
Runner Heartbeats Lease (/api/v1/runner/tasks/heartbeat)
      ↓
Runner Reports Result (/api/v1/runner/tasks/{id}/result)
      ↓
Application State Updates (COMPLETED / NEEDS_ACTION)
```

---

## Production Security & Isolation Matrix

| Scenario | Expected Outcome | Verification Status |
|---|---|---|
| Invalid JWT Token | `HTTP 401 Unauthorized` | PASS |
| Cross-User Task Access | `HTTP 404 Not Found` | PASS |
| Expired Runner Token | `HTTP 401 Unauthorized` | PASS |
| Expired Task Lease | Reclaimed by Active Runner | PASS |
| Duplicate Result Submission | Idempotent `HTTP 200` | PASS |
| Cross-Tenant Artifact Download | `HTTP 404 Not Found` | PASS |
| Hardcoded Localhost in Bundle | Zero matches in `dist/` | PASS |

---

## Real PostgreSQL & Redis Test Suite Execution

```text
Backend Tests (PostgreSQL 17 + Redis 7): 162 passed in 14.06s
Runner Tests: 18 passed in 0.49s
Frontend Production Build (Vite): PASS (dist/ created)
PostgreSQL Schema Migration Head: PASS (c3d4e5f6a7b8)
Artifact Storage Abstraction: PASS (3/3 unit tests passing)
```
