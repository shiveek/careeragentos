# Windows Local Runner Installation & Operational Setup Guide

## Overview

The **CareerAgentOS Windows Runner** is a lightweight, secure local daemon that executes browser automation workflows (via Playwright) directly on the user's PC while using **CareerAgentOS Cloud** as the central control plane.

---

## 1. Prerequisites & System Requirements

- **Operating System**: Windows 10 / Windows 11 (64-bit)
- **Browser**: Google Chrome or Chromium installed locally (or bundled Playwright Chromium)
- **Network**: HTTPS access to your deployed CareerAgentOS Cloud instance (e.g. `https://api.careeragentos.com`)

---

## 2. Fast Installation Options

### Option A: Standalone Executable (Recommended)

1. Download `CareerAgentOSRunner.exe` or extract the `CareerAgentOSRunner/` package.
2. Store the folder in your user directory, e.g.:
   `C:\Users\<User>\AppData\Local\CareerAgentOSRunner\`

### Option B: PyInstaller Packaging Script

If compiling from source:
```cmd
python runner/build_runner_exe.py
```
This produces `dist/CareerAgentOSRunner/CareerAgentOSRunner.exe`.

---

## 3. Interactive First-Run Setup & Cloud Enrollment

Launch `CareerAgentOSRunner.exe` without arguments to enter setup mode.

```text
=====================================================
       CareerAgentOS Local Runner Setup
=====================================================
Enter CareerAgentOS Cloud URL [https://api.careeragentos.com]: https://app.careeragentos.com
Enter Runner Name [Desktop-PC-Runner]: Primary-Workstation-Runner
Enter Enrollment Code: ENROLL-98765-XYZ
```

### What Happens Under the Hood:
1. Runner contacts `POST /api/v1/runners/enroll` with the one-time enrollment code.
2. Cloud issues a **scoped runner JWT token**.
3. Secure local configuration file is written to:
   `%APPDATA%\CareerAgentOS\runner_config.json`
4. The runner secret token is stored with restricted file permissions on your PC and **NEVER** transmitted back to the browser frontend or logged.

---

## 4. Local Configuration Structure

Files created under `%APPDATA%\CareerAgentOS\`:

```text
%APPDATA%\CareerAgentOS\
├── config.json              # Cloud URL, runner ID, execution mode
├── runner_secret.key        # Encrypted scoped runner JWT token
├── profile/                 # Persistent local browser profile (cookies/sessions remain 100% local)
└── logs/                    # Redacted local execution logs
    └── runner_latest.log
```

> [!SECURITY NOTICE]
> Passwords for external job boards (LinkedIn, Indeed, Lever, Greenhouse) are **NEVER** uploaded to CareerAgentOS Cloud. Authentication sessions are persisted locally inside `%APPDATA%\CareerAgentOS\profile\`.

---

## 5. Running the Service

### Start Service

```cmd
CareerAgentOSRunner.exe --run
```

### Check Status

```cmd
CareerAgentOSRunner.exe --status
```

### Unenroll / Reset Token

```cmd
CareerAgentOSRunner.exe --unenroll
```

---

## 6. Runner Lifecycle States

- `STARTING` — Reading local configuration and initializing browser runtime.
- `CONNECTED` — Enrolled and sending 30s heartbeats to Cloud API.
- `IDLE` — Waiting for queued `ApplicationTask`.
- `CLAIMING_TASK` — Atomically leasing queued task from `/api/v1/runners/lease`.
- `EXECUTING` — Executing site-specific form adapter.
- `WAITING_FOR_HUMAN` — Checkpoint active for CAPTCHA, MFA, or ungrounded questions.
- `REPORTING` — Reporting execution result payload back to Cloud.
- `STOPPING` — Clean shutdown of Playwright context.

---

## 7. Troubleshooting & Support

| Symptom | Cause | Solution |
| :--- | :--- | :--- |
| `ENROLLMENT_EXPIRED` | Code expired (15-min limit) | Generate a new enrollment code in Cloud Dashboard. |
| `WAITING_FOR_HUMAN` | CAPTCHA or missing field | Complete the action in the opened browser window and click Continue in Cloud Dashboard. |
| `LEASE_TIMEOUT` | PC put to sleep mid-task | Re-run runner service; backend safely releases expired leases. |
