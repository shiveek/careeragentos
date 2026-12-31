# Application Orchestration & Approval Gate Architecture

## Architecture Overview

CareerAgentOS orchestrates candidate applications through a multi-stage, evidence-grounded pipeline. A job listing discovered via web discovery or user entry passes through automated match scoring, tailored resume generation, and evidence-grounded answer formulation before hitting a **Mandatory User Approval Gate**.

```text
  [JobListing / Discovery]
              │
              ▼
    [JD Analysis & Parsing]
              │
              ▼
   [Semantic Candidate Match]
              │
              ▼
 [Resume Tailoring & PDF Artifact]
              │
              ▼
[Evidence-Grounded Answer Generation]
              │
              ▼
 ┌──────────────────────────────────┐
 │  MANDATORY USER APPROVAL GATE    │
 │  (State: READY_FOR_USER_APPROVAL)│
 └─────────────────┬────────────────┘
                   │ Candidate Clicks "Approve Application"
                   ▼
       (State: USER_APPROVED)
                   │
                   ▼
     [ApplicationTask Queueing]
                   │
                   ▼
     [Windows Local Runner Execution]
```

---

## 1. Evidence-Grounded Answer Generation

`ApplicationAnswerService` generates proposed answers to job application form questions based strictly on verified candidate evidence in `CandidateProfile`, `CandidateSkill`, `CandidateProject`, and `CandidateEvidence`.

### Rules & Safety Guarantees:
- **Zero Fabrication**: If candidate evidence does not verify an answer, the answer is flagged as:
  `ans_text = "UNKNOWN — Requires human candidate input."`
  `requires_review = True`
  `verified = False`
- **Auditability**: Proposed answers reference source evidence IDs.
- **Review UI**: Answers with `requires_review = True` show warning badges on the Frontend Review Screen (`ApplicationReviewView.jsx`).

---

## 2. Mandatory User Approval Gate

No application task can be queued or executed by the Local Runner without explicit candidate consent.

### Backend Enforcement:
- `POST /api/v1/applications/{id}/approve` updates the application status from `READY_FOR_USER_APPROVAL` to `USER_APPROVED`.
- `Application.is_approved` is set to `True`, recording `approved_at` and `approved_by_user_id`.
- The task queueing service verifies `application.is_approved == True`. If false, task creation returns `400 BAD REQUEST`.

### Material Data Invalidation Rule:
If the job description, resume tailoring version, or application answers are updated after approval:
`ApplicationOrchestrator.invalidate_approval_if_modified()` is automatically triggered:
```python
application.is_approved = False
application.approved_at = None
application.status = ApplicationStatus.READY_FOR_USER_APPROVAL
```
This forces the user to review and re-approve the modified application data.

---

## 3. Human Checkpoint Integration

When the Local Runner encounters unexpected situations during execution (e.g. CAPTCHAs, MFA, or ungrounded questions), it transitions to `WAITING_FOR_HUMAN`:

1. Runner halts automation and emits a human checkpoint event.
2. Cloud API updates task state to `requires_human_action = True`.
3. User receives a notification in the UI dashboard.
4. User completes the required action in their local browser window and clicks **Resume Execution**.
5. Runner resumes execution safely without duplicating form steps.
