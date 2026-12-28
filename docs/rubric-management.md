# Rubric management API

BE-06 provides admin-only rubric configuration for two independent evaluation rounds: `online` and `offline`. BE-07 adds immutable version creation and stronger request validation. BE-08 adds the draft/active/frozen lifecycle and frozen-version resolution.

Each round has its own rubric versions, criteria, maximum marks, judge assignments, evaluations, and scoring records. Versions are numbered independently for each round. Evaluations retain a foreign-key reference to the exact rubric version they were created against.

All routes are under `/api/v1/rubrics` and require an authenticated admin session. The router uses the shared `require_admin` dependency from BE-05.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/` | Create the next empty draft rubric for a round |
| GET | `/` | List rubrics with their criteria |
| GET | `/{rubric_id}` | Fetch one rubric |
| POST | `/{rubric_id}/versions` | Create a new draft version from a frozen rubric |
| POST | `/{rubric_id}/activate` | Move a configured draft into the active state |
| POST | `/{rubric_id}/freeze` | Freeze an active rubric before judging begins |
| POST | `/{rubric_id}/criteria` | Add a criterion to an editable rubric |
| PATCH | `/{rubric_id}/criteria/{criterion_id}` | Edit or deactivate a criterion in an editable rubric |
| PUT | `/{rubric_id}/criteria/order` | Replace the complete criterion order |

## Lifecycle

Rubrics move forward through these states:

`draft → active → frozen`

- **Draft:** newly created or versioned rubric. Criteria can be configured.
- **Active:** admin has marked the configured rubric as ready for the round. It remains editable during final preparation.
- **Frozen:** immutable scoring definition. This is the only state eligible for evaluation creation and for use as the source of a new version.

Transitions are one-way. Repeating a transition or skipping a state returns HTTP 409. Both activation and freezing require at least one active criterion; otherwise the API returns HTTP 422. The freeze operation sets `frozen_at` and `effective_at`.

Example:

```http
POST /api/v1/rubrics/{rubric_id}/activate
POST /api/v1/rubrics/{rubric_id}/freeze
```

All lifecycle endpoints are admin-only. A judge or unauthenticated caller cannot activate or freeze a rubric.

## Create a rubric

Create an online or offline draft:

```http
POST /api/v1/rubrics
Content-Type: application/json

{"round": "online"}
```

The first version in a round is numbered 1. Each subsequent rubric in that round receives the next version number. A new rubric starts in `draft` status.

## Create a new version

Once a rubric has been frozen, an admin can create an independent draft from it:

```http
POST /api/v1/rubrics/{frozen_rubric_id}/versions
```

The server allocates the next version number for that round and copies every criterion, including its description, maximum marks, order, and active state. The new rubric and its criteria receive new IDs. The source version is never edited. Only frozen rubrics with at least one active criterion can be versioned.

Concurrent attempts to allocate the same round/version are protected by the database unique constraint and return HTTP 409 so the client can retry.

## Applicable rubric selection

Evaluation creation must call `get_applicable_frozen_rubric(db, assignment.round)` and persist the returned rubric's ID and active-criteria maximum on the new evaluation. The helper selects the highest-numbered frozen version for that round and returns HTTP 409 if none exists.

Once created, an evaluation must keep that stored `rubric_id`. It must not resolve the latest rubric again when the evaluation is read or updated; this preserves historical score meaning when a later version is frozen.

BE-11's evaluation creation flow should use this helper. Assignments remain round-scoped and do not themselves pin a rubric version.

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

Criteria can be changed while the rubric is draft or active. Inactive criteria remain in the response and are excluded from the calculated `max_total`. Frozen criteria cannot be modified or deactivated in place.

## Reorder criteria

Send every criterion ID belonging to the rubric exactly once, in the desired order. Empty, partial, duplicate, or foreign-ID lists are rejected. The backend assigns contiguous zero-based order indices.

## Rules and response behaviour

- Rubric and criterion mutations are allowed only while the rubric is in `draft` or `active` status.
- Attempts to modify a frozen rubric return HTTP 409.
- Invalid lifecycle transitions return HTTP 409.
- Activation/freezing a rubric without active criteria returns HTTP 422.
- Creating a version from a non-frozen rubric returns HTTP 409.
- Invalid input returns HTTP 422; unknown IDs return HTTP 404.
- Every rubric response includes `max_total`, calculated as the sum of active criteria's `max_marks`.
- Criteria are returned in `order_index` order.
- Existing evaluations retain their `rubric_id`; version creation never updates evaluations or source criteria.
- Online and offline rubric versions are numbered independently. API round values are `online` and `offline`.

## Validation and lifecycle boundary

BE-07 owns version allocation, cloning, and validation. BE-08 owns lifecycle transitions and the reusable resolver for evaluation-time selection. The evaluation creation endpoint is delivered by BE-11 and must use the resolver documented above.
