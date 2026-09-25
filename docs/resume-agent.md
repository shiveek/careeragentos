# Phase 8 — Evidence-Grounded Resume Agent

## Purpose

The Evidence-Grounded Resume Agent tailors a candidate's master resume (`ResumeDocument`) to a specific Job Description (`JobDescription`) and Job Match Analysis (`JobMatch`) while strictly enforcing a **Zero AI Hallucination Rule**.

---

## Pipeline & Architecture

```text
Candidate Knowledge Base       Master Resume Document       Structured Job Description & Fit Match
 (Skills, Projects, Evidence)       (Immutable Raw Text)         (Required/Preferred Skills, Match)
           │                                │                               │
           └────────────────────────────────┼───────────────────────────────┘
                                            ▼
                                  ResumeAgent Service
                                (AIProvider Abstraction)
                                            │
                                            ▼
                                  ClaimValidator Engine
                            (Deterministic Evidence Filter)
                                            │
                                            ▼
                                 ResumeTailoringVersion
                        (PostgreSQL & /api/v1/resume-tailoring)
                                            │
                                            ▼
                                   Phase 9: PDF Renderer
```

---

## Key Rules & Zero-Fabrication Enforcement

1. **Strict Evidence Grounding**: The AI may ONLY include candidate facts supported by:
   - Candidate Knowledge Base (`skills`, `projects`, `evidence`)
   - Master Resume raw text (`ResumeDocument`)
   - Explicit evidence records (`CandidateEvidence`)
2. **Unsupported Claims Rejection**: If the Job Description requires technologies (e.g., `Docker`, `Kubernetes`, `AWS`, `Terraform`) or scale metrics (e.g. `millions of requests`) that are not present in the candidate's data, the `ClaimValidator` **rejects the claim**, appends an explicit warning, and omits the statement.
3. **Master Resume Immutability**: The master resume document (`ResumeDocument`) is never modified during tailoring. Tailoring operations create new deterministic version records (`ResumeTailoringVersion`).

---

## Domain Model Entities

### `ResumeDocument`
- Immutable source-of-truth master resume stored by the candidate.

### `ResumeSection`
- Parsed section block (`summary`, `skills`, `experience`, `projects`, `education`, `certifications`, `achievements`, `other`).

### `ResumeClaim`
- Traceable claim record linked to `ResumeSection` and `CandidateEvidence`.

### `ResumeTailoringVersion`
- Tailored output containing structured content (`tailored_content`), alignment report (`alignment_report`), version number (`version`), and warnings (`warnings`).

---

## API Endpoints

### Master Resumes (`/api/v1/resumes`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/resumes` | Create master resume & parse sections |
| `GET` | `/api/v1/resumes` | List user's master resumes |
| `GET` | `/api/v1/resumes/{resume_id}` | Get single master resume with sections |
| `DELETE` | `/api/v1/resumes/{resume_id}` | Delete master resume |

### Resume Tailoring (`/api/v1/resume-tailoring`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/resume-tailoring` | Generate evidence-validated tailored resume version |
| `GET` | `/api/v1/resume-tailoring` | List user's tailored resume versions |
| `GET` | `/api/v1/resume-tailoring/{tailoring_id}` | Retrieve single tailored resume version |
| `DELETE` | `/api/v1/resume-tailoring/{tailoring_id}` | Delete tailored resume version |

---

## Security & Multi-Tenant Isolation

- Strict user ownership checks: `WHERE user_id = current_user.id`.
- User A cannot view, tailor, retrieve, or delete User B's master resumes or tailored versions.
- Cross-user attempts return `404 Not Found` without revealing resource existence.
