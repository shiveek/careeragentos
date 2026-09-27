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
from app.api.runner_tasks import router as runner_tasks_router
from app.api.runners import router as runners_router
from app.api.users import router as users_router

app = FastAPI(
    title="CareerAgentOS API",
    description="AI-powered autonomous career agent",
    version="0.1.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
    ],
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






@app.get("/")
def root():
    return {
        "name": "CareerAgentOS",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
    }