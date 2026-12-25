# Evaluation workflow

This document describes the BE-09 through BE-24 backend workflow for PS03.

## Judge lifecycle

1. `GET /api/v1/judge/assignments` returns only the authenticated judge's
   assignments. Use `?status=not_started|draft|submitted|reopened` to filter.
2. `POST /api/v1/judge/assignments/{assignment_id}/draft` lazily creates one
   draft against the highest-version frozen rubric for that round. The same
   assignment can never receive a second evaluation.
3. `PATCH /api/v1/evaluations/{evaluation_id}/draft` accepts partial marks and
   optional comments. Marks must belong to the pinned rubric, be non-negative,
   and not exceed each criterion maximum. Drafts may be incomplete.
4. `POST /api/v1/evaluations/{evaluation_id}/submit` requires
   `{ "confirm": true }`. Every active criterion must have a mark. The backend
   recalculates totals, records `submitted_at`, writes an audit event, and
   transactionally locks the evaluation row while changing it to `submitted`.
5. Submitted evaluations reject judge edits. An admin can reopen them with a
   non-empty reason; the assigned judge may then edit and resubmit.

## Admin monitoring and export

`GET /api/v1/admin/evaluations` supports combined `judge_id`, `team_id`,
`round`, `domain`, and `status` filters, plus stable `limit`/`offset`
pagination. `GET /api/v1/admin/evaluations/summary` returns expected,
not-started, draft, submitted, reopened, pending, and incomplete counts.

`GET /api/v1/admin/evaluations/{evaluation_id}` exposes criterion definitions,
marks, totals, comments, submission time, rubric version, team context, and
append-only audit history. Private comments are not included in exports.

`GET /api/v1/admin/exports/evaluations?format=json` returns the versioned PS04
contract. `format=csv` returns one row per expected assignment and only fills
evaluation-detail columns for currently submitted evaluations. See
[the PS04 contract](ps4-export-contract.md) for field definitions and open
integration questions.

## Transaction and privacy rules

Evaluation mutation paths use row-level database locks. Marks, totals, status,
timestamps, and audit events commit in one transaction. Ownership is resolved
from the assignment join on every judge-facing evaluation request, so changing
an ID cannot expose another judge's record. Teams are not given any score API.
