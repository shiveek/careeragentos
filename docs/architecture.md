# System Architecture — CareerAgentOS

CareerAgentOS is an autonomous AI-powered career agent designed around a verified, evidence-grounded candidate knowledge base.

---

## Technical Stack

- **Framework**: FastAPI (Async-capable, Pydantic V2 schemas, OpenAPI spec)
- **Database**: PostgreSQL 17 (Relational persistence for users, candidate profiles, skills, projects, evidence)
- **Cache & Queue**: Redis 7
- **ORM & Migrations**: SQLAlchemy 2.x (Typed Mapped ORM) & Alembic
- **Authentication**: Argon2 password hashing + JWT Bearer tokens (`/api/v1/auth/token`)
- **Testing**: Pytest, HTTPX TestClient, SQLite/PostgreSQL test environments

---

## Data Flow & System Hierarchy

```mermaid
graph TD
    User["Authenticated User"] -->|JWT Auth| AuthLayer["FastAPI Auth Layer (get_current_user)"]
    AuthLayer -->|1:1 Relationship| Profile["Candidate Profile"]
    Profile -->|1:N Cascade| Skills["Candidate Skills"]
    Profile -->|1:N Cascade| Projects["Candidate Projects"]
    Profile -->|1:N Cascade| Evidence["Candidate Evidence (Trust Layer)"]
    
    subgraph Future AI Agent Pipeline
        Evidence --> MatchEngine["Future Match Engine"]
        Skills --> MatchEngine
        Projects --> MatchEngine
        MatchEngine --> ResumeAgent["Future Resume Agent"]
        MatchEngine --> ApplicationRunner["Future Application Runner"]
    end
```

---

## Data Isolation & Security

- **Strict User Scoping**: Candidate profiles are bound 1-to-1 to a User UUID.
- **Resource Ownership Enforcement**: Every skill, project, and evidence CRUD action is filtered by `candidate_profile_id == current_user.profile.id`. Attempts to access resources belonging to other users return `404 Not Found` (preventing ID enumeration).
- **Password & Token Hygiene**: Argon2 password hashing (`pwdlib[argon2]`); secrets and private claims are strictly excluded from response payloads and logs.
