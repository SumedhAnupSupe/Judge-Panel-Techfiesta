# API contract

Application endpoints are versioned under `/api/v1`. JSON is the default request/response format.

## Initial infrastructure endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | API welcome |
| GET | `/api/v1/health/live` | Process liveness |
| GET | `/api/v1/health/ready` | Database connectivity/readiness |

## Planned endpoint groups

| Group | Example path | Responsibility |
|---|---|---|
| Auth | `/api/v1/auth/login` | Login, logout, current user |
| Judge | `/api/v1/judge/assignments` | Judge's assigned teams |
| Rubrics | `/api/v1/rubrics/{round}` | Active rubric retrieval |
| Admin rubrics | `/api/v1/admin/rubrics` | Create, edit, version, freeze |
| Evaluations | `/api/v1/evaluations/{id}/draft` | Save/resume draft |
| Submission | `/api/v1/evaluations/{id}/submit` | Validate, calculate, lock |
| Admin evaluations | `/api/v1/admin/evaluations` | Monitor progress |
| Reopening | `/api/v1/admin/evaluations/{id}/reopen` | Reopen with reason |
| Export | `/api/v1/admin/exports/evaluations` | PS04 data export |

These are proposed contracts. Agree on request/response schemas before frontend and backend implementation proceeds in parallel.

## Contract rules
- Use stable resource IDs, not display names, for relationships.
- Return explicit evaluation status.
- Include rubric version and round in evaluation context.
- Return criterion IDs and maximum marks so forms are data-driven.
- Never accept a client-supplied total as authoritative.
- Use appropriate HTTP status codes and consistent error responses.
- Enforce role and assignment permissions on the backend.
