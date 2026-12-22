# Rubric management API

BE-06 provides admin-only rubric configuration for two independent evaluation rounds: `online` and `offline`. BE-07 adds immutable version creation and stronger request validation.

Each round has its own rubric versions, criteria, maximum marks, judge assignments, evaluations, and scoring records. Versions are numbered independently for each round. Evaluations retain a foreign-key reference to the exact rubric version they were created against.

All routes are under `/api/v1/rubrics` and require an authenticated admin session. The router uses the shared `require_admin` dependency from BE-05.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/` | Create the next empty draft rubric for a round |
| GET | `/` | List rubrics with their criteria |
| GET | `/{rubric_id}` | Fetch one rubric |
| POST | `/{rubric_id}/versions` | Create a new draft version from a frozen rubric |
| POST | `/{rubric_id}/criteria` | Add a criterion to a draft |
| PATCH | `/{rubric_id}/criteria/{criterion_id}` | Edit or deactivate a criterion in a draft |
| PUT | `/{rubric_id}/criteria/order` | Replace the complete criterion order |

## Create a rubric

Create an online or offline draft:

```http
POST /api/v1/rubrics
Content-Type: application/json

{"round": "online"}
```

The first version in a round is numbered 1. Each subsequent rubric in that round receives the next version number. A new rubric starts in `draft` status.

## Create a new version

Once a rubric has been frozen (the lifecycle transition is handled by BE-08), an admin can create an independent draft from it:

```http
POST /api/v1/rubrics/{frozen_rubric_id}/versions
```

The server allocates the next version number for that round and copies every criterion, including its description, maximum marks, order, and active state. The new rubric and its criteria receive new IDs. The source version is never edited. Only frozen rubrics with at least one active criterion can be versioned.

Concurrent attempts to allocate the same round/version are protected by the database unique constraint and return HTTP 409 so the client can retry.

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

If `order_index` is omitted, the criterion is appended. Names are trimmed and cannot be blank. Maximum marks must be positive and support up to two decimal places.

## Edit or deactivate a criterion

PATCH accepts any subset of `name`, `description`, `max_marks`, `order_index`, and `is_active`. To deactivate without deleting historical references:

```json
{"is_active": false}
```

Inactive criteria remain in the response and are excluded from the calculated `max_total`.

## Reorder criteria

Send every criterion ID belonging to the rubric exactly once, in the desired order. Empty, partial, duplicate, or foreign-ID lists are rejected. The backend assigns contiguous zero-based order indices.

## Rules and response behaviour

- Rubric and criterion mutations are allowed only while the rubric is in `draft` status.
- Attempts to modify a frozen rubric return HTTP 409.
- Creating a version from a non-frozen rubric returns HTTP 409.
- A version source must contain at least one active criterion; otherwise the request returns HTTP 422.
- Invalid input returns HTTP 422; unknown IDs return HTTP 404.
- Every rubric response includes `max_total`, calculated as the sum of active criteria's `max_marks`.
- Criteria are returned in `order_index` order.
- Existing evaluations retain their `rubric_id`; version creation never updates evaluations or source criteria.
- Online and offline rubric versions are numbered independently. API round values are `online` and `offline`.

## Validation and lifecycle boundary

BE-07 owns version allocation, cloning, and validation. BE-08 owns the admin freeze/lifecycle endpoint and evaluation-time selection of the applicable frozen version. A rubric must therefore be frozen through the BE-08 lifecycle before it can be used as a version source.
