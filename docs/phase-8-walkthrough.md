# Phase 8 Walkthrough — Evidence-Grounded Resume Agent

This document details the architecture, database schema, claim validation logic, and step-by-step API verification commands for **Phase 8: Evidence-Grounded Resume Agent**.

---

## Architecture Overview

```text
                     +---------------------------------------+
                     |         Master Resume Document        |
                     +---------------------------------------+
                                         |
                                         v
                     +---------------------------------------+
                     |             ResumeParser              |
                     | (Headers, Sections, Extracted Claims) |
                     +---------------------------------------+
                                         |
                                         v
+-------------------+ +--------------------+ +-----------------------+
|  Job Description  | |  Match Analysis    | | Candidate Knowledge   |
| (Target Requirements)| (Gaps & Fit Scores)| | Base (Evidence Layer) |
+-------------------+ +--------------------+ +-----------------------+
          \                   |                   /
           \                  v                  /
            +-----------------------------------+
            |            ResumeAgent            |
            |   (Structured Prompt Tailoring)   |
            +-----------------------------------+
                              |
                              v
            +-----------------------------------+
            |          ClaimValidator           |
            | (Rejects hallucinated tech/claims)|
            +-----------------------------------+
                              |
                              v
            +-----------------------------------+
            |     ResumeTailoringVersion        |
            | (Persisted Tailored Executions)   |
            +-----------------------------------+
```

---

## Key Features Implemented

1. **Master Resume Storage & Parsing**:
   - `ResumeDocument`: Stores raw text and structured resume types (`master` vs `tailored`).
   - Immutability: Once a `master` resume is tailored or referenced, it cannot be corrupted by tailoring runs.
   - `ResumeParser`: Deterministically parses text into structured `ResumeSection` records (`Header`, `Summary`, `Experience`, `Skills`, `Education`) and extracts testable `ResumeClaim` records.

2. **Evidence-Grounded AI Tailoring Agent (`ResumeAgent`)**:
   - Analyzes target `JobDescription` and `JobMatch` analysis.
   - Focuses experience bullet points on matching skills while keeping claims strictly grounded in the candidate's verified knowledge base and master resume.
   - Generates structured modifications (`summary_modifications`, `bullet_tailoring`, `skill_adjustments`, `keyword_enrichment`).

3. **Factual Claim & Anti-Hallucination Enforcement (`ClaimValidator`)**:
   - Cross-references all newly generated claims and bullet points against candidate skills, projects, master resume text, and verified evidence.
   - Automatically detects and flags hallucinated technologies (e.g. claims of `Kubernetes` when candidate only knows `Docker`), unverified metric scale exaggerations, and title escalations.

4. **Database Persistence & Migrations**:
   - Migration `e6f0a1b2c3d4_add_resume_agent_tables.py` creates `resume_documents`, `resume_sections`, `resume_claims`, and `resume_tailoring_versions`.
   - Supports both PostgreSQL and SQLite (`JSON_TYPE` wrapper).

---

## Step-by-Step API Verification Walkthrough

### 1. Authenticate & Get Access Token
```powershell
$tokenResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/token" `
  -Method Post `
  -ContentType "application/x-www-form-urlencoded" `
  -Body @{ username="candidate@example.com"; password="password123" }

$headers = @{ Authorization = "Bearer $($tokenResponse.access_token)" }
```

### 2. Create Master Resume
```powershell
$resumeBody = @{
    title = "Master Software Engineer Resume"
    is_master = $true
    raw_content = @"
JOHN DOE
Python Backend Engineer
john@example.com | San Francisco, CA

SUMMARY
Backend engineer with 4 years of experience building Python and FastAPI microservices.

SKILLS
Python, FastAPI, PostgreSQL, SQL, Docker, Redis, REST APIs, Git

EXPERIENCE
Software Engineer | Acme Corp | 2022 - Present
- Built RESTful web APIs using Python and FastAPI for high-traffic microservices.
- Optimized database queries in PostgreSQL, reducing query latency by 30%.
- Integrated Redis caching layer for session management.

EDUCATION
B.S. Computer Science | State University | 2018 - 2022
"@
} | ConvertTo-Json

$resume = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/resumes" `
  -Method Post `
  -Headers $headers `
  -ContentType "application/json" `
  -Body $resumeBody

$masterResumeId = $resume.id
```

### 3. Parse Master Resume into Sections & Claims
```powershell
$parseResult = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/resumes/$masterResumeId/parse" `
  -Method Post `
  -Headers $headers
```

### 4. Tailor Resume for Target Job Match
```powershell
$tailorBody = @{
    master_resume_id = $masterResumeId
    job_description_id = "YOUR_JD_UUID_HERE"
    job_match_id = "YOUR_MATCH_UUID_HERE"
    target_role_title = "Senior Python Developer"
    tailoring_notes = "Highlight PostgreSQL optimization and FastAPI experience"
} | ConvertTo-Json

$tailoredVersion = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/resume-tailoring/tailor" `
  -Method Post `
  -Headers $headers `
  -ContentType "application/json" `
  -Body $tailorBody
```

---

## Automated Test Execution

Run the complete 88-test test suite:
```powershell
$env:DATABASE_URL="sqlite:///:memory:"
$env:REDIS_URL="redis://localhost:6379/0"
$env:JWT_SECRET_KEY="test_secret_key"
$env:PYTHONPATH="backend"
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v
```

Expected result: `88 passed`
