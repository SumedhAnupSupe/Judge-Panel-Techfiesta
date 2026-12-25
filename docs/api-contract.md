# API contract

Application endpoints are versioned under `/api/v1`. JSON is the default request/response format.

## Initial infrastructure endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | API welcome |
| GET | `/api/v1/health/live` | Process liveness |
| GET | `/api/v1/health/ready` | Database connectivity/readiness |

## Implemented endpoint groups

| Group | Example path | Responsibility |
|---|---|---|
| Auth | `/api/v1/auth/login` | Login, logout, current user |
| Judge | `/api/v1/judge/assignments` | Judge-scoped assignments and scoring context |
| Admin assignments | `/api/v1/admin/assignments` | Create, list, and inspect expected assignments |
| Rubrics | `/api/v1/rubrics` | Admin rubric lifecycle and criterion management |
| Drafts | `/api/v1/judge/assignments/{id}/draft`, `/api/v1/evaluations/{id}/draft` | Create, save, and resume drafts |
| Submission | `/api/v1/evaluations/{id}/submit` | Validate, calculate, and lock |
| Admin evaluations | `/api/v1/admin/evaluations` | Filtered monitoring and summary counts |
| Detail/history | `/api/v1/admin/evaluations/{id}` | Score record and audit history |
| Reopening | `/api/v1/admin/evaluations/{id}/reopen` | Reopen with a mandatory reason |
| Export | `/api/v1/admin/exports/evaluations?format=json|csv` | PS04 data export |

All protected routes use the HTTP-only session cookie from `/auth/login`.
Judge routes are scoped to the authenticated judge's assignments. Admin routes
require the admin role. Evaluation round values are `online` and `finale`. A
missing evaluation row is represented as `not_started`; persisted states are
`draft`, `submitted`, and `reopened`.

Draft marks are submitted as `{ "marks": [{ "criterion_id": "...", "marks": 18.00 }], "comments": "optional" }`.
`null` marks remove an existing draft mark. Submit requires `{ "confirm": true }`;
the server recalculates `total_score` and `max_total` and ignores client totals.

Errors retain FastAPI's `detail` field for compatibility and add a stable
`error` object with `code` and `message`. Validation errors use code
`validation_error`; business and authorization errors use `http_<status>`.

## Contract rules
- Use stable resource IDs, not display names, for relationships.
- Return explicit evaluation status.
- Include rubric version and round in evaluation context.
- Return criterion IDs and maximum marks so forms are data-driven.
- Never accept a client-supplied total as authoritative.
- Use appropriate HTTP status codes and consistent error responses.
- Enforce role and assignment permissions on the backend.
