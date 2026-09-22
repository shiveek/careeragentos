# CareerAgentOS

AI-powered autonomous career agent.

## Vision

CareerAgentOS discovers relevant jobs, analyzes job descriptions,
matches them against a verified candidate profile, generates
evidence-grounded tailored resumes, and tracks application outcomes.

## Architecture

- Frontend: React + Vite
- Backend: FastAPI
- Database: PostgreSQL
- Queue: Redis
- AI: OpenAI API
- Agent orchestration: LangGraph
- Browser automation: Playwright

## Project Structure

```text
frontend/       React web application
backend/        FastAPI backend
runner/         Local browser execution agent
resume-engine/  Resume generation system
docs/           Architecture and project documentation