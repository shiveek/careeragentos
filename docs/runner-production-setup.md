# CareerAgentOS — Local Browser Runner Setup Guide

## Overview

The **Local Browser Runner** (`runner/`) runs locally on your workstation computer. It pairs with the cloud API over public HTTPS to claim application tasks, run browser interaction automation (Playwright), and report results.

> [!IMPORTANT]
> The browser automation runner must remain local to your machine. CareerAgentOS does NOT run Playwright in the cloud, store site passwords in the database, or auto-solve CAPTCHAs/MFAs.

---

## Installation & Setup

1. **Clone & Install Dependencies**:
   ```bash
   cd runner
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Configure Environment (`runner/.env`)**:
   ```ini
   API_BASE_URL=https://api.careeragentos.com
   POLL_INTERVAL_SECONDS=10
   BROWSER_HEADLESS=false
   ```

3. **Enroll Runner Node**:
   - Log into CareerAgentOS Cloud Dashboard at `https://app.careeragentos.com`.
   - Go to **Local Runner** section and click **Generate Enrollment Code**.
   - Copy the short-lived code (e.g. `ENROLL-A1B2C3`).

4. **Exchange Code for Scoped Token**:
   ```bash
   python -m runner.app.main --enroll ENROLL-A1B2C3
   ```
   This automatically saves your scoped token (`CAREERAGENTOS_RUNNER_TOKEN=ca_runner_...`) into `runner/.env`.

5. **Start Task Worker Daemon**:
   ```bash
   python -m runner.app.main
   ```

---

## Human Checkpoints (CAPTCHA / MFA / Attestations)

When a target job portal presents a CAPTCHA, MFA prompt, or custom questionnaire:
1. The local runner pauses execution.
2. The task status transitions to `WAITING_FOR_HUMAN` and application status updates to `NEEDS_ACTION`.
3. Complete the prompt manually in the Playwright browser window.
4. Click **Resume Task** on the Cloud Dashboard to queue execution resumption.
