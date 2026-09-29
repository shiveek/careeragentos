# Local Browser Runner Architecture & User Guide

## Overview

The **CareerAgentOS Local Browser Runner** (`runner/`) is a lightweight desktop worker application running on the candidate's PC. It polls the CareerAgentOS cloud backend for authorized `ApplicationTask` records, opens local Playwright browser contexts, executes form operations against supported application connectors (including local mock environments), detects human checkpoints (CAPTCHA, MFA, legal attestations), and reports results back to the cloud source of truth.

---

## Key Principles

1. **Cloud Source of Truth**: The local runner never creates standalone task state. All tasks are created and owned by the cloud database.
2. **Scoped Authentication**: The runner authenticates via a hashed scoped token issued by `POST /api/v1/runners/register`. No raw passwords or user credentials are stored.
3. **Zero AI Fabrication**: Legal attestations, background disclosures, and sensitive fields (visa, disability, salary, veteran status) are NEVER automatically guessed or fabricated. Encountering unverified form fields triggers a **Human Checkpoint** (`WAITING_FOR_HUMAN`).
4. **URL Security**: Strict URL scheme and hostname validation. Rejects `file://`, `javascript:`, and internal IP sweeps.

---

## Directory Structure

```text
runner/
├── app/
│   ├── config.py           # Configuration loader (.env and CLI)
│   ├── client.py           # Async HTTP REST client for Cloud API
│   ├── auth.py             # Scoped runner token storage & header builder
│   ├── url_validator.py    # URL scheme & safety validation
│   ├── browser.py          # Playwright BrowserManager lifecycle
│   ├── execution.py        # Task execution dispatcher & payload validator
│   ├── checkpoints.py      # Human checkpoint detector (CAPTCHA / MFA / Legal)
│   ├── connectors/         # Website Connector architecture
│   │   ├── base.py         # ApplicationConnector interface
│   │   └── mock_site.py    # MockJobSite connector for test domains
│   ├── task_worker.py      # Main polling loop & task heartbeat engine
│   └── main.py             # CLI entrypoint (login, start, status, revoke)
├── tests/                  # Local runner Pytest suite (18 tests)
├── requirements.txt
├── .env.example
└── README.md
```

---

## CLI Usage

### 1. Register Runner
```powershell
python -m runner.app.main login --token <CANDIDATE_JWT_TOKEN> --name "My Workstation Runner"
```

### 2. Check Connection Status
```powershell
python -m runner.app.main status
```

### 3. Start Runner Worker
```powershell
python -m runner.app.main start
```

---

## Task Execution & Human Checkpoints

When the runner encounters a checkpoint:
1. Automated Playwright execution halts immediately.
2. Task result is reported to cloud as `WAITING_FOR_HUMAN` with `requires_human_action=true`.
3. Application state is updated to `NEEDS_ACTION`.
4. Control is surrendered to candidate via dashboard / CLI output.
