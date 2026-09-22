# CareerAgentOS — Engineering Rules & Guidelines

1. **Architecture Preservation**: Preserve existing FastAPI, PostgreSQL, Redis, JWT authentication, SQLAlchemy, and Alembic architecture unless there is a strong technical reason to change it.
2. **Type Annotations**: Use Python type hints on function signatures, variables, and parameters across the backend codebase.
3. **SQLAlchemy 2.x Style**: Use modern SQLAlchemy 2.x typed ORM style (`Mapped[...]`, `mapped_column(...)`, `select(...)`, `db.scalar(...)`, `relationship(...)`).
4. **Pydantic Schemas**: Use Pydantic V2 schemas (`BaseModel`, `ConfigDict(from_attributes=True)`) for all API input and output validation.
5. **Separation of Concerns**: Keep business logic out of route functions where practical; utilize service functions and dependency injection.
6. **Password Security**: Never store plaintext passwords. Always use Argon2 password hashing.
7. **Privacy & Log Hygiene**: Never log passwords, JWT secrets, API keys, or private resume contents.
8. **Evidence Grounding**: Candidate claims must be strictly evidence-grounded.
9. **Zero AI Fabrication**: Never invent candidate skills, experience, technologies, achievements, dates, or qualifications.
10. **Alembic Database Migrations**: Every database schema change must be executed via an Alembic migration.
11. **Testing**: Every new API endpoint and model must have corresponding automated tests (`pytest`).
12. **API Versioning**: Keep all public APIs versioned under `/api/v1`.
13. **HTTP Status Codes**: Use clear and standard HTTP status codes (`200 OK`, `201 Created`, `204 No Content`, `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `409 Conflict`, `422 Unprocessable Entity`).
14. **Backward Compatibility**: Maintain backward compatibility with existing working endpoints (`/`, `/health`, `/api/v1/users`, `/api/v1/auth/token`, `/api/v1/users/me`).
15. **Scope Control — Browser Automation**: Do not implement browser auto-application yet.
16. **Scope Control — Resume Engine**: Do not implement AI resume generation yet.
17. **Scope Control — Job Scraping**: Do not implement external job scraping yet.
