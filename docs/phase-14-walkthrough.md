# Phase 14 Walkthrough — Job Discovery + Scheduling

## Executive Summary

Phase 14 implements automated job discovery, provider connector integration, normalization, multi-stage deduplication, automatic JD analysis, semantic fit scoring, ranking, eligibility policy evaluation, and database-backed schedule execution.

---

## 1. Domain Models & Alembic Migration

- **Alembic Migration**: `d4e5f6a7b8c9` (`add_job_discovery_tables`) applied to PostgreSQL.
- **ORM Models**: `JobSource`, `JobListing`, `JobDiscoveryRun`, `JobSearchProfile`, `JobApplicationPolicy`, `JobSchedule` in [`backend/app/models/job_discovery.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/models/job_discovery.py).

---

## 2. Connector Architecture & Connectors

Implemented `JobSourceConnector` protocol with provider support for:
- **Ashby**: Public Job Postings API connector ([`ashby.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_sources/ashby.py))
- **Lever**: Postings API connector ([`lever.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_sources/lever.py))
- **Greenhouse**: Public Boards API connector ([`greenhouse.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_sources/greenhouse.py))
- **RSS**: Feed xml connector ([`rss.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_sources/rss.py))
- **Generic JSON**: Endpoint mapping connector ([`generic_json.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_sources/generic_json.py))
- **Registry**: Factory pattern ([`registry.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_sources/registry.py))

---

## 3. Deduplication, Ranking & Eligibility

- **Deduplication Engine**: Primary `(source_type, external_id)` -> Secondary `canonical_url` -> Fallback `SHA-256(company + title + location + description)` ([`job_deduplication.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_deduplication.py)).
- **Ranking Engine**: Explainable scoring based on candidate profile match, skill coverage, role match, location alignment, and preferred keywords ([`job_ranking.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_ranking.py)).
- **Eligibility Engine**: Evaluates application policy threshold, blacklisted companies, blocked keywords, missing required skills, and human review requirement ([`job_eligibility.py`](file:///c:/Users/DELL/OneDrive/Desktop/careeragentos/backend/app/services/job_eligibility.py)).

---

## 4. Verification Matrix & Test Results

- **Backend Test Suite**: **`174 passed`** (`.venv\Scripts\python.exe -m pytest backend/tests`)
- **Runner Unit Suite**: **`18 passed`** (`.venv\Scripts\python.exe -m pytest runner/tests`)
- **Frontend Production Build**: **`PASS`** (`npm run build` in `frontend/`)
- **Total Passing Automated Tests**: **`192 passing tests`**
