# Phase 7 Local Execution & Verification Walkthrough

This guide provides the exact commands and workflow to run, test, and verify **Phase 7 — Semantic Job Match Engine** locally.

---

## Prerequisites

1. PostgreSQL 17 & Redis 7 running via Docker Compose:
   ```powershell
   docker-compose up -d
   ```

2. Python virtual environment activated:
   ```powershell
   cd backend
   .venv\Scripts\Activate.ps1
   ```

---

## Step 1: Run Database Migrations

Apply the latest database migration `d5e9f0a1b2c3`:

```powershell
python -m alembic upgrade head
```

Verify current migration revision:

```powershell
python -m alembic current
```
*Expected Output*: `d5e9f0a1b2c3 (head)`

---

## Step 2: Run Full Automated Test Suite

Run the complete 53-test suite including unit, integration, and security tests:

```powershell
python -m pytest -v
```

*Expected Output*: `53 passed in X.XXs`

---

## Step 3: Local FastAPI Server Startup

Start the FastAPI application:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

- **Interactive API Documentation (Swagger UI)**: `http://localhost:8000/docs`
- **Health Endpoint**: `http://localhost:8000/health`

---

## Step 4: Step-by-Step API Verification Workflow

### 1. Register & Authenticate User
```http
POST /api/v1/users
Content-Type: application/json

{
  "email": "candidate@example.com",
  "password": "Password123!",
  "full_name": "Jane Candidate"
}
```

Obtain JWT Token:
```http
POST /api/v1/auth/token
Content-Type: application/x-www-form-urlencoded

username=candidate@example.com&password=Password123!
```

### 2. Create Candidate Knowledge Base
```http
POST /api/v1/candidate-profile
Authorization: Bearer <TOKEN>
Content-Type: application/json

{
  "headline": "Software Engineer Intern",
  "summary": "Bachelor's degree in Computer Science. Strong Python programming skills.",
  "location": "Bangalore, India",
  "graduation_year": 2026,
  "preferred_roles": "Software Engineer Intern"
}
```

Add Skills:
```http
POST /api/v1/candidate-profile/skills
Authorization: Bearer <TOKEN>
Content-Type: application/json

{ "skill_name": "Python", "proficiency": "Advanced" }
```

Add Project:
```http
POST /api/v1/candidate-profile/projects
Authorization: Bearer <TOKEN>
Content-Type: application/json

{
  "name": "AgentCart",
  "description": "FastAPI e-commerce microservices platform",
  "technologies": "Python, FastAPI, PostgreSQL"
}
```

### 3. Analyze a Job Description
```http
POST /api/v1/jd/analyze
Authorization: Bearer <TOKEN>
Content-Type: application/json

{
  "description": "Title:\nSoftware Engineer Intern\n\nResponsibilities:\n* Build APIs using Python and FastAPI.\n* Work with SQL databases.\n\nRequired:\n* Python\n* SQL\n* REST APIs\n\nPreferred:\n* FastAPI\n* Docker\n\nLocation:\nBangalore, India"
}
```
Save the returned `id` as `JOB_DESCRIPTION_ID`.

### 4. Generate Job Fit Match
```http
POST /api/v1/matches/{JOB_DESCRIPTION_ID}
Authorization: Bearer <TOKEN>
```
*Response*:
```json
{
  "overall_score": 88.5,
  "education_status": "aligned",
  "location_status": "aligned",
  "role_status": "aligned",
  "matched_required_skills": [
    {
      "job_skill": "Python",
      "candidate_skill": "Python",
      "matched": true,
      "confidence": 0.8,
      "evidence_status": "evidenced"
    }
  ],
  "missing_preferred_skills": ["Docker"],
  "explanation": "Job Fit Score: 88.5/100.0..."
}
```

### 5. Refresh & Retrieve Match
```http
POST /api/v1/matches/{JOB_DESCRIPTION_ID}/refresh
Authorization: Bearer <TOKEN>
```

Retrieve Match History:
```http
GET /api/v1/matches
Authorization: Bearer <TOKEN>
```
