# Phase 6 — Job Description (JD) Analyzer

## Overview & Purpose

The Job Description (JD) Analyzer transforms raw, unstructured job description text into a structured, machine-readable, schema-validated representation. Future CareerAgentOS agents (Candidate Match Engine, Resume Agent, Application Agent) consume this structured analysis to perform automated evidence matching, ATS gap analysis, and tailored application generation.

---

## Architecture

```
User (HTTP Request)
       │
       ▼
   FastAPI API Router (/api/v1/jd)
       │
       ▼
   JDAnalyzer Service
       │
       ├─────────────────────────────────┐
       ▼                                 ▼
   AIProvider Abstraction         Normalization Engine
  (OpenAI / Mock Provider)      (Deterministic Post-Processing)
       │
       ▼
  PostgreSQL (JobDescription Entity)
```

1. **API Router (`app/api/jd.py`)**: Authenticates JWT token, validates payload length, injects `AIProvider`, and manages authorization/persistence.
2. **JD Analyzer Service (`app/services/jd_analyzer.py`)**: Validates input text, prompts the AI provider, and invokes post-processing normalization.
3. **AI Provider Abstraction (`app/services/ai_provider.py`)**: Decouples OpenAI SDK interaction (`OpenAIProvider`) from test execution (`MockAIProvider`).
4. **Normalization Engine (`app/services/normalization.py`)**: Deterministically cleans punctuation, trims whitespace, deduplicates skills case-insensitively, and preserves distinct technical entities.
5. **Database Persistence (`app/models/job_description.py`)**: Saves both raw JD and parsed JSONB structures in PostgreSQL tied to the user.

---

## Schema Specifications

### AI Output & Parsing Schema (`JDAnalysisResult`)

| Field | Type | Description |
| :--- | :--- | :--- |
| `role_title` | `str \| None` | Explicit job title/role |
| `company_name` | `str \| None` | Hiring organization |
| `location` | `str \| None` | Office location / region |
| `employment_type` | `str \| None` | Full-time, Part-time, Internship, etc. |
| `experience_level` | `str \| None` | Entry-level, Senior, Internship, etc. |
| `required_skills` | `list[str]` | Must-have technical or soft skills |
| `preferred_skills` | `list[str]` | Nice-to-have skills |
| `education_requirements` | `list[str]` | Required/preferred academic degrees |
| `responsibilities` | `list[str]` | Core job duties |
| `qualifications` | `list[str]` | Key experience qualifications |
| `keywords` | `list[str]` | Domain terms and tools |
| `remote_policy` | `str \| None` | Remote, Hybrid, On-site |
| `visa_or_work_authorization`| `list[str]` | Work authorization / sponsorship details |
| `compensation_details` | `list[str]` | Salary range or stipend info |
| `other_requirements` | `list[str]` | Additional constraints |
| `confidence_notes` | `list[str]` | Ambiguities or caveats |

---

## AI Provider Abstraction & Structured Output

To prevent hallucinated JSON schemas or fragile regex parsing, CareerAgentOS uses the official OpenAI Pydantic structured outputs API (`client.beta.chat.completions.parse`).

```python
class OpenAIProvider(AIProvider):
    def parse_structured_output(self, prompt: str, system_instruction: str, schema: type[T]) -> T:
        client = openai.OpenAI(api_key=self.api_key)
        completion = client.beta.chat.completions.parse(
            model=self.model_name,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt},
            ],
            response_format=schema,
        )
        return completion.choices[0].message.parsed
```

### System Instruction Constraint

```text
You are a job-description information extraction system.
Extract only facts explicitly stated or strongly implied by the supplied job description.
Do not infer candidate qualifications.
Do not invent requirements.
Do not recommend candidates.
Do not score candidates.
Do not modify the meaning of the job description.
```

---

## Deterministic Normalization Rules

Post-processing cleans AI outputs without invoking an LLM:

1. **Casing & Deduplication**: `["Python", "python", "PYTHON"]` -> `["Python"]`.
2. **Entity Preservation**: Distinct frameworks and languages remain separate:
   - `React` vs `React Native`
   - `Java` vs `JavaScript`
3. **Artifact Removal**: Strips surrounding quotes, trailing commas, and leading punctuation artifacts.

---

## API Endpoints

All endpoints require JWT Bearer authentication under `/api/v1/jd`.

### `POST /api/v1/jd/analyze`
- **Request**: `{ "description": "Full job description text..." }`
- **Response**: `201 Created` with full `JDAnalysisResponse`.

### `GET /api/v1/jd`
- **Response**: `200 OK` list of analyzed job descriptions belonging to the authenticated user.

### `GET /api/v1/jd/{analysis_id}`
- **Response**: `200 OK` single analyzed job description. Returns `404 Not Found` if the analysis ID does not belong to the user.

### `DELETE /api/v1/jd/{analysis_id}`
- **Response**: `204 No Content`. Returns `404 Not Found` if the analysis ID does not belong to the user.

---

## Security & Data Privacy

- **User Isolation**: Cross-user data leaks are prevented at the database query level (`WHERE user_id = current_user.id`).
- **No Secret Exposure**: `OPENAI_API_KEY` is restricted to backend environment variables and is never exposed to the client.
- **Log Hygiene**: Raw job descriptions and API credentials are omitted from application logs.

---

## Testing Strategy

- All tests run 100% offline using `MockAIProvider` dependency overrides.
- Verification includes:
  - Phase M Test JD text analysis
  - Input validation (empty/whitespace/length limit)
  - Skill normalization & technology preservation
  - End-to-end API CRUD flow
  - Cross-user authorization isolation
  - Error mapping (AI timeout -> 503, Auth failure -> 502)
