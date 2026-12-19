# Architecture

## Decision
Use a **modular monolith**: one FastAPI backend, one React frontend, and one PostgreSQL database. Modules are separated by business responsibility, not deployed as independent services. Microservices, Redis, Celery and Kubernetes are out of scope unless a real requirement justifies them.

## High-level flow
```text
Browser -> React + TypeScript -> REST/JSON -> FastAPI
                                            |
                              API routers -> Services
                                            |
                                  SQLAlchemy models
                                            |
                                        PostgreSQL
```

## Backend layers
- `api/`: HTTP routes, dependencies and status codes.
- `schemas/`: Pydantic request/response contracts.
- `services/`: business logic and transaction boundaries.
- `models/`: SQLAlchemy persistence models.
- `core/`: settings, security and shared dependencies.
- `database/`: engine, sessions and declarative base.
- `migrations/`: Alembic schema history.

Keep routes thin. Services enforce authorization and business rules; frontend route guards are only a UX feature.

## Planned modules
1. Authentication and roles (admin, judge).
2. Judges, teams and judge-team-round assignments.
3. Round-specific rubrics, criteria, versions and freezing.
4. Draft evaluation and criterion marks.
5. Transactional submission, locking and reopening.
6. Audit history.
7. Structured export for PS04.

## Data integrity
- PostgreSQL is the source of truth.
- Use foreign keys, unique constraints and check constraints.
- Use Alembic for every schema change.
- Every evaluation retains the exact rubric version used.
- Frozen rubrics are immutable; create a new version.
- Enforce assignment ownership on every relevant backend operation.
- Submission runs in a transaction and locks the evaluation row (e.g. PostgreSQL `SELECT ... FOR UPDATE`).
- Submitted evaluations cannot be edited by judges.
- Reopening requires an admin reason and audit record.
- Totals are calculated by the backend, never trusted from the browser.

## Security direction
Use server-managed sessions with HTTP-only cookies. Add CSRF protection for state-changing requests and secure cookie settings in HTTPS environments. Configure credentialed CORS only for explicitly allowed origins. Hash passwords with Argon2.

## Local services
Frontend :5173 · Backend :8000 · PostgreSQL :5432. Docker Compose provides the shared development environment.
