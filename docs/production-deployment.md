# CareerAgentOS — Production Deployment Architecture & Guide

## Architecture Overview

CareerAgentOS separates cloud services from local workstation browser automation:

```text
                    ┌──────────────────────┐
                    │   React Frontend      │
                    │   Public HTTPS        │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │   FastAPI Backend     │
                    │   Public HTTPS API    │
                    └───────┬──────┬───────┘
                            │      │
                   ┌────────┘      └─────────┐
                   ▼                         ▼
          ┌────────────────┐       ┌────────────────┐
          │ Managed        │       │ Managed        │
          │ PostgreSQL     │       │ Redis/Valkey   │
          └────────────────┘       └────────────────┘
                            │
                            ▼
                   ┌──────────────────┐
                   │ Object Storage   │
                   │ Resume PDFs      │
                   └──────────────────┘

User Workstation PC
   │
   ▼
Local Browser Runner Node
   │
   │ HTTPS + scoped runner token (X-Runner-Token)
   ▼
CareerAgentOS API
```

---

## Service Components

| Component | Target Hosting Stack | Production Configuration |
|---|---|---|
| **Frontend** | Vercel / Netlify | React + Vite bundle over HTTPS |
| **Backend API** | Render / Railway / AWS ECS | FastAPI running Uvicorn over HTTPS |
| **Database** | Managed PostgreSQL (Supabase / Render / AWS RDS) | PostgreSQL 17 with Alembic migrations |
| **Caching & Queue** | Managed Redis / Valkey (Upstash / Redis Cloud) | Redis 7+ via TLS (`REDIS_URL`) |
| **Artifact Storage** | AWS S3 / Cloudflare R2 / MinIO | S3-compatible bucket via `S3ArtifactStorage` |
| **Local Runner** | User Workstation PC | Python 3.12 + Playwright CLI executable |

---

## Environment Variable Schema

### Backend API Variables (`backend/.env`)

```ini
APP_ENV=production
API_BASE_URL=https://api.careeragentos.com
FRONTEND_URL=https://app.careeragentos.com
CORS_ORIGINS=https://app.careeragentos.com

DATABASE_URL=postgresql+psycopg://user:password@pg-host:5432/careeragentos
REDIS_URL=rediss://default:password@redis-host:6379/0

JWT_SECRET_KEY=production_32char_minimum_secret_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

RUNNER_TOKEN_EXPIRY_HOURS=720
RUNNER_HEARTBEAT_TIMEOUT_SECONDS=180
RUNNER_TASK_LEASE_SECONDS=900

ARTIFACT_STORAGE_BACKEND=s3
S3_ENDPOINT=https://s3.us-east-1.amazonaws.com
S3_BUCKET=careeragentos-production-artifacts
S3_REGION=us-east-1
S3_ACCESS_KEY=AKIA...
S3_SECRET_KEY=wJalr...
```

### Frontend Build Variables (`frontend/.env`)

```ini
VITE_API_BASE_URL=https://api.careeragentos.com
```

### Runner Workstation Variables (`runner/.env`)

```ini
API_BASE_URL=https://api.careeragentos.com
CAREERAGENTOS_RUNNER_TOKEN=ca_runner_xxxxxxxxxxxxxxxxxxxxxxxx
RUNNER_ID=workstation-node-01
POLL_INTERVAL_SECONDS=10
BROWSER_HEADLESS=false
```

---

## Deployment & Rollback Strategy

1. **Database Migration Execution**:
   ```bash
   python -m alembic -c backend/alembic.ini upgrade head
   ```

2. **Health Verification**:
   ```bash
   curl -i https://api.careeragentos.com/health
   curl -i https://api.careeragentos.com/ready
   ```

3. **Rollback Procedure**:
   - Revert database migration: `python -m alembic -c backend/alembic.ini downgrade -1`
   - Re-deploy previous container image commit digest via backend cloud hosting provider.
