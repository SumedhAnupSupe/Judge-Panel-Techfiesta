# Rubric management API

BE-06 provides admin-only rubric configuration for two independent evaluation rounds: `online` and `offline`.

Each round has its own rubric versions, criteria, maximum marks, judge assignments, evaluations, and scoring records. The same API and database tables support both rounds; every record is scoped by its round and rubric relationship. Online and offline scores are never combined automatically.

All routes are under `/api/v1/rubrics` and require an authenticated admin session. The router uses the shared `require_admin` dependency from BE-05; judges and unauthenticated users cannot manage rubrics.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/` | Create the next rubric version for a round |
| GET | `/` | List rubrics with their criteria |
| GET | `/{rubric_id}` | Fetch one rubric |
| POST | `/{rubric_id}/criteria` | Add a criterion |
| PATCH | `/{rubric_id}/criteria/{criterion_id}` | Edit a criterion or deactivate it |
| PUT | `/{rubric_id}/criteria/order` | Replace the complete criterion order |

## Create a rubric

Create an online rubric:

```http
POST /api/v1/rubrics
Content-Type: application/json

{"round": "online"}
```

Create an offline rubric:

```http
POST /api/v1/rubrics
Content-Type: application/json

{"round": "offline"}
```

Rubric versions are numbered independently per round. A new rubric starts in `draft` status.

## Add a criterion

```http
POST /api/v1/rubrics/{rubric_id}/criteria
Content-Type: application/json

{
  "name": "Technical implementation",
  "description": "Quality and completeness of the implementation",
  "max_marks": "30.00"
}
```

If `order_index` is omitted, the criterion is appended after the current last criterion. Maximum marks must be positive and support up to two decimal places.

## Edit or deactivate a criterion

PATCH accepts any subset of `name`, `description`, `max_marks`, `order_index`, and `is_active`. To deactivate without deleting historical references:

```json
{"is_active": false}
```

Inactive criteria remain in the response and retain their order, but are excluded from the rubric's calculated `max_total`.

## Reorder criteria

Send every criterion ID belonging to the rubric exactly once, in the desired order:

```json
{
  "criterion_ids": [
    "00000000-0000-0000-0000-000000000001",
    "00000000-0000-0000-0000-000000000002"
  ]
}
```

The backend assigns contiguous zero-based order indices. Partial lists, duplicates, and IDs from another rubric are rejected.

## Rules and response behaviour

- Rubric and criterion mutations are allowed only while the rubric is in `draft` status.
- Attempts to modify a frozen rubric return HTTP 409.
- Invalid input returns HTTP 422.
- Unknown rubric or criterion IDs return HTTP 404.
- Every rubric response includes `max_total`, calculated by the backend as the sum of `max_marks` for active criteria. Clients must not submit or calculate this value themselves.
- Criteria are returned in `order_index` order.
- Criteria are deactivated rather than deleted so that future evaluation records can preserve references.
- Online and offline rubric versions are numbered independently.
- The API round values are `online` and `offline`; `finale` is not a supported round value.

## Validation

Unit tests cover active-criterion total calculation, frozen-rubric rejection, and input validation. API routes use the shared admin guard; integration tests should run against the configured PostgreSQL database in CI.
