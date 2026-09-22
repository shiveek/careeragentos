# Phase 7 — Semantic Job Match Engine

## Purpose

The Semantic Job Match Engine compares a structured Job Description (`JobDescription`) against the authenticated candidate's verified Knowledge Base (`CandidateProfile`, `CandidateSkill`, `CandidateProject`, `CandidateEvidence`) to produce an explainable **Job Fit Score** and detailed breakdown.

---

## Pipeline & Architecture

```text
Candidate Knowledge Base                Structured Job Description
 (Skills, Projects, Evidence)                (Required & Preferred Skills)
           │                                            │
           └─────────────────────┬──────────────────────┘
                                 ▼
                         MatchEngine Service
                                 │
         ┌───────────────────────┼───────────────────────┐
         ▼                       ▼                       ▼
Skill Normalization       Evidence Mapping        Scoring Model
 (Alias dictionary)     (Verified/Unverified)    (6-Factor Weighting)
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 ▼
                           JobMatch Entity
                  (PostgreSQL & /api/v1/matches)
                                 │
                                 ▼
                         Future Resume Agent
```

---

## Scoring Formula & Weights

The **Job Fit Score** (0.0 to 100.0) is calculated deterministically based on 6 weighted components:

| Component | Weight | Calculation Strategy |
| :--- | :--- | :--- |
| **Required Skills** | **40%** | `(matched_required / total_required) * 100`. Neutral (100%) if 0 required skills specified. |
| **Preferred Skills** | **15%** | `(matched_preferred / total_preferred) * 100`. Neutral (100%) if 0 preferred skills specified. |
| **Education** | **15%** | `100.0` if candidate profile education/summary aligns; `50.0` if `insufficient_data`. |
| **Role Alignment** | **10%** | `100.0` if target job title overlaps candidate preferred roles/headline; `50.0` if `insufficient_data`. |
| **Location Alignment** | **10%** | `100.0` if job is remote or location matches candidate preference; `50.0` if `insufficient_data`. |
| **Evidence Strength** | **10%** | Average confidence score across matched skills (`1.0` if verified evidence exists, `0.8` if unverified project/evidence exists, `0.5` if candidate possesses skill without evidence records). |

---

## Skill Normalization & Alias Strategy

The matching engine uses a deterministic canonical alias dictionary before string comparison:

- **Canonical Aliases**:
  - `REST API`, `REST APIs`, `RESTful API`, `RESTful APIs` -> `REST API`
  - `postgres`, `postgresql`, `postgres sql` -> `PostgreSQL`
  - `py` -> `Python`
  - `js` -> `JavaScript`
  - `ts` -> `TypeScript`
  - `docker container` -> `Docker`
  - `k8s` -> `Kubernetes`

- **Distinct Entity Preservation**:
  Strict exclusion rules prevent inappropriate matching between distinct technologies:
  - `React` vs `React Native`
  - `Java` vs `JavaScript`
  - `AWS` vs `Azure`
  - `PostgreSQL` vs `MySQL`
  - `FastAPI` vs `Flask`
  - `C` vs `C++` vs `C#`

---

## Evidence Mapping & Missing Data Handling

### Distinguishing Absence of Evidence
- **Possessed but Un-evidenced**: If a candidate lists a skill (e.g. `Docker`) in their profile but has no associated projects or evidence records, the skill is marked as `"not_evidenced"` with confidence `0.5`. The system **does not** claim the candidate lacks the skill.
- **Evidenced**: If associated projects/evidence exist, the skill is marked as `"evidenced"` with confidence `0.8` (or `1.0` if at least one evidence record is verified).
- **Missing Required Skill**: If the candidate profile does not list the required skill at all, it is marked as a gap in `missing_required_skills`.

### Neutral Missing Data Strategy
When candidate information (e.g., relocation willingness, complete degree details) is absent, the engine reports `"insufficient_data"` rather than penalizing the candidate as a negative match.

---

## Security & Tenant Ownership

- All queries enforce `WHERE user_id = current_user.id`.
- User A cannot trigger, retrieve, refresh, or delete User B's job matches.
- Attempting to access another user's job description or match returns `404 Not Found` without leaking data existence.

---

## API Endpoints (`/api/v1/matches`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/matches/{job_description_id}` | Generate or update job match for a job description owned by user |
| `POST` | `/api/v1/matches/{job_description_id}/refresh` | Recalculate/refresh match analysis |
| `GET` | `/api/v1/matches` | List all job matches belonging to the current user |
| `GET` | `/api/v1/matches/{match_id}` | Retrieve single job match by ID |
| `DELETE` | `/api/v1/matches/{match_id}` | Delete job match by ID |

---

## Future Integration

```text
Candidate Knowledge Base
         +
Structured Job Description
         │
         ▼
  Job Fit Engine (Phase 7)
         │
         ▼
  Evidence Mapping & Match Result
         │
         ▼
  Resume Agent (Future Phase) -> Tailored Resume Generation
```
