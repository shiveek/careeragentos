from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.application_tasks import router as application_tasks_router
from app.api.applications import router as applications_router
from app.api.auth import router as auth_router
from app.api.candidate_profile import router as candidate_profile_router
from app.api.jd import router as jd_router
from app.api.matches import router as matches_router
from app.api.resume_artifacts import router as resume_artifacts_router
from app.api.resume_tailoring import router as resume_tailoring_router
from app.api.resumes import router as resumes_router
from app.api.job_discovery import router as job_discovery_router
from app.api.runner_tasks import router as runner_tasks_router
from app.api.runners import router as runners_router
from app.api.users import router as users_router

from app.core.config import settings

app = FastAPI(
    title="CareerAgentOS API",
    description="AI-powered autonomous career agent",
    version="0.1.0",
)

cors_sources = settings.cors_origins or settings.frontend_url
allowed_origins = [origin.strip() for origin in cors_sources.split(",") if origin.strip()]
if settings.app_env.lower() != "production" and "http://localhost:5173" not in allowed_origins:
    allowed_origins.append("http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(candidate_profile_router)
app.include_router(jd_router)
app.include_router(matches_router)
app.include_router(resumes_router)
app.include_router(resume_tailoring_router)
app.include_router(resume_artifacts_router)
app.include_router(applications_router)
app.include_router(application_tasks_router)
app.include_router(runners_router)
app.include_router(runner_tasks_router)
app.include_router(job_discovery_router)


@app.get("/")
def root():
    return {
        "name": "CareerAgentOS",
        "status": "running",
        "version": "0.1.0",
        "env": settings.app_env,
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
    }


@app.get("/ready")
def ready():
    from fastapi.responses import JSONResponse
    from app.db.session import SessionLocal
    from sqlalchemy import text

    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "unavailable"
    finally:
        db.close()

    is_ready = db_status == "connected"
    payload = {
        "status": "ready" if is_ready else "degraded",
        "database": db_status,
        "environment": settings.app_env,
    }
    if not is_ready:
        return JSONResponse(status_code=503, content=payload)
    return payload