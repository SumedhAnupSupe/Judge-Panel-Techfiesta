# PS04 evaluation export contract

- **Contract version:** 1.0 (draft, pending PS04 confirmation)
- **Owner:** PS03 supplies the export; PS04 consumes it and calculates final team scores.

This document defines the data PS03 can export from its existing evaluation records. It is a data contract only: it does not add an API, database field, score calculation, or delivery mechanism.

## Proposed contract decisions (pending PS04 confirmation)

- The export represents **every expected judge-assignment**. An assignment is the record linking one judge, one team, and one round.
- The primary export form is CSV with **one row per assignment**. It is not one row per criterion.
- Team and judge records include both their internal UUID and their stable external ID.
- Criterion scores are carried in `criterion_marks_json`. This allows a row to describe the exact rubric version used even when different evaluations use different rubric versions.
- PS03 supplies individual evaluation totals and criterion marks only. **PS04 calculates the final team score.** PS03 neither exports a final team-score field nor defines or infers an aggregation formula.
- Judge comments are excluded. They are private and must not appear in JSON, CSV, or a future export implementation.

## Record scope and statuses

Within the selected round/filter scope, the export includes every team that has
at least one expected `Assignment`. For every included team, it includes one
row for every expected judge-assignment, whether or not an `Evaluation`
exists and whether its status is `draft`, `submitted`, or `reopened`.

Each row represents one judge-assignment, not one team. A team with multiple
expected judges therefore has multiple rows. Teams without any expected
assignments do not receive rows unless a separate requirement confirms that
they must be included.

The CSV is a snapshot of the latest persisted database state when the export
is generated. Rows are sorted deterministically by `team_id` ascending and
then `judge_id` ascending.

| Export status | Source | Meaning |
|---|---|---|
| `not_evaluated` | Assignment exists; no Evaluation exists | The expected judge has not started an evaluation. This is an export-only value, not a database enum value. |
| `draft` | `Evaluation.status = draft` | An evaluation exists but is not submitted. |
| `submitted` | `Evaluation.status = submitted` | The evaluation is submitted. |
| `reopened` | `Evaluation.status = reopened` | A previously submitted evaluation was reopened and the judge's latest submission is still required. |

The implemented database values are `online` and `offline` for `round`, and `draft`, `submitted`, and `reopened` for an evaluation status. Do not use the stale `finale` value in new contract material.

## Fields

All UUID values are serialized as canonical UUID strings. Decimal score values are JSON numbers in the JSON representation and decimal strings in CSV. Timestamps, when present, are ISO 8601 timestamps with an offset.

| Field | Type | Nullable | Meaning / source |
|---|---|---:|---|
| `assignment_id` | UUID string | No | Internal `Assignment.id`; the row's expected judge-assignment identifier. |
| `assignment_external_id` | string | Yes | `Assignment.external_id`; the model permits it to be absent. |
| `round` | string enum | No | Assignment round: `online` or `offline`. |
| `team_id` | UUID string | No | Internal `Team.id`. |
| `team_external_id` | string | No | Stable `Team.external_id`. |
| `judge_id` | UUID string | No | Internal `Judge.id`. |
| `judge_external_id` | string | No | Stable `Judge.external_id`. |
| `evaluation_id` | UUID string | Yes | Internal `Evaluation.id`; null for `not_evaluated`. |
| `evaluation_status` | string enum | No | One of the four export statuses above. |
| `submitted_at` | ISO 8601 timestamp string | Yes | Stored `Evaluation.submitted_at`; null when no value is stored. See the open timestamp question below. |
| `rubric_id` | UUID string | Yes | Internal `Rubric.id` pinned by the evaluation; null for `not_evaluated`. |
| `rubric_version` | integer | Yes | `Rubric.version`; null for `not_evaluated`. Versions are unique only within a round. |
| `evaluation_total_score` | decimal | Yes | Backend-persisted `Evaluation.total_score`, not a PS04 final team score; null for `not_evaluated`, `draft`, and `reopened`. |
| `evaluation_max_total` | decimal | Yes | Backend-persisted `Evaluation.max_total` for that evaluation's rubric snapshot; null for `not_evaluated`, `draft`, and `reopened`. |
| `criterion_marks_json` | JSON array encoded as a CSV field | Yes | Criterion entries for the evaluation's exact rubric; null for `not_evaluated`. Each entry contains `criterion_id`, `marks`, and `max_marks`. |

`criterion_marks_json` entries have this shape:

| Key | Type | Nullable | Meaning / source |
|---|---|---:|---|
| `criterion_id` | UUID string | No | Internal `Criterion.id`. |
| `marks` | decimal | No | `EvaluationMark.marks`. |
| `max_marks` | decimal | No | `Criterion.max_marks` from the criterion referenced by the mark. |

An evaluation may have fewer mark rows than its rubric has criteria, especially while it is a draft. Missing marks must never be silently turned into zero.

## Proposed lifecycle and score-availability semantics

The rules in this section are **proposed PS03 contract decisions pending PS04
confirmation**. They preserve one current-export row per assignment and do not
add fields or a PS03 final-score calculation.

### Draft evaluations

- Export any partially entered criterion marks that are currently saved.
- Set `evaluation_status` to `draft`.
- Set `evaluation_total_score` and `evaluation_max_total` to null, even if
  marks are present.
- Draft marks are not valid submitted scores. PS04 must not use a draft
  evaluation when calculating a final team score.

### Reopened evaluations

- When an admin reopens an evaluation, set `evaluation_status` to `reopened`.
- Export current saved criterion marks when they are available.
- Set `evaluation_total_score` and `evaluation_max_total` to null while the
  evaluation is reopened. Reopened marks are not valid submitted scores and
  PS04 must not use them in a final team score.
- The assigned judge, not the admin, edits and resubmits the evaluation.
- Reopening is intended to require an admin reason.

### Resubmitted evaluations

- Export only the latest persisted state of an evaluation; do not emit a
  second row for an earlier draft, submission, or reopening.
- Once the judge resubmits, export the updated criterion marks and the newly
  calculated individual evaluation total and maximum with
  `evaluation_status` set to `submitted`.
- Earlier values and actions belong in audit history, not duplicate rows in
  the current export.

### Final team score

PS04 calculates the final team score. It must remain unavailable until every
expected judge has submitted that judge's latest evaluation. A `draft`,
`reopened`, or `not_evaluated` assignment makes the final team score
unavailable. This is a PS04 consumption rule: PS03 supplies only individual
evaluation data and does not add a final-score field to this export.

## Intended audit history

Audit history is intended to preserve relevant lifecycle changes separately
from the one-row current export. For each applicable event it should record:

- the actor (admin or judge);
- the action performed;
- previous and new values where applicable;
- the reopening reason; and
- the event timestamp.

The existing `EvaluationAudit` model has `actor_id`, `actor_type`, `action`,
`old_values`, `new_values`, `reason`, and `created_at` fields. This verifies
that the data model can represent these audit details. It does **not** verify
that every intended action is currently logged, that reopening reasons are
enforced, or that the intended lifecycle workflow has been implemented.

## JSON representation

JSON is included here as an unambiguous representation of one CSV row, not a confirmed delivery format. The outer `contract_version` is export metadata, not a persisted PS03 domain field.

```json
{
  "contract_version": "1.0",
  "assignments": [
    {
      "assignment_id": "d6d3177b-e93d-4a49-91db-5f1a2d515651",
      "assignment_external_id": "assignment-001",
      "round": "online",
      "team_id": "1ba85512-688b-4c8a-a947-903d91544c8c",
      "team_external_id": "team-001",
      "judge_id": "ed0b9647-f40a-45c2-a073-755eb673ef55",
      "judge_external_id": "judge-001",
      "evaluation_id": "5c27486e-da65-4d0e-a9fc-9b959a9db9d1",
      "evaluation_status": "submitted",
      "submitted_at": "2026-12-22T00:00:00+00:00",
      "rubric_id": "b99c749b-a57c-49a6-b0b7-c91d7d85bf16",
      "rubric_version": 1,
      "evaluation_total_score": 86.00,
      "evaluation_max_total": 100.00,
      "criterion_marks_json": [
        {
          "criterion_id": "62a27c56-3ad6-4fc1-baf0-2f838184f6c6",
          "marks": 22.00,
          "max_marks": 25.00
        },
        {
          "criterion_id": "0a748aa4-1c94-4f49-9db2-66f74a4c8397",
          "marks": 20.00,
          "max_marks": 25.00
        },
        {
          "criterion_id": "c6dcc94c-5b12-4bd0-a51e-6c67880e4854",
          "marks": 23.00,
          "max_marks": 25.00
        },
        {
          "criterion_id": "8f68a8c4-2e0a-4cc3-b1e8-747761856469",
          "marks": 21.00,
          "max_marks": 25.00
        }
      ]
    }
  ]
}
```

The UUIDs above are illustrative only. They do not identify fixture or production records.

## CSV representation

The CSV uses UTF-8 encoding, a header row, comma delimiters, and standard CSV quoting. `criterion_marks_json` is a JSON array serialized into one quoted CSV cell. The header order is part of version 1.0:

```text
assignment_id,assignment_external_id,round,team_id,team_external_id,judge_id,judge_external_id,evaluation_id,evaluation_status,submitted_at,rubric_id,rubric_version,evaluation_total_score,evaluation_max_total,criterion_marks_json
```

Representative submitted row:

```csv
d6d3177b-e93d-4a49-91db-5f1a2d515651,assignment-001,online,1ba85512-688b-4c8a-a947-903d91544c8c,team-001,ed0b9647-f40a-45c2-a073-755eb673ef55,judge-001,5c27486e-da65-4d0e-a9fc-9b959a9db9d1,submitted,2026-12-22T00:00:00+00:00,b99c749b-a57c-49a6-b0b7-c91d7d85bf16,1,86.00,100.00,"[{""criterion_id"":""62a27c56-3ad6-4fc1-baf0-2f838184f6c6"",""marks"":22.00,""max_marks"":25.00},{""criterion_id"":""0a748aa4-1c94-4f49-9db2-66f74a4c8397"",""marks"":20.00,""max_marks"":25.00},{""criterion_id"":""c6dcc94c-5b12-4bd0-a51e-6c67880e4854"",""marks"":23.00,""max_marks"":25.00},{""criterion_id"":""8f68a8c4-2e0a-4cc3-b1e8-747761856469"",""marks"":21.00,""max_marks"":25.00}]"
```

The sample is one row from the deterministic `team_id`, then `judge_id`,
ordering. It does not stand for a team summary: another expected judge for
the same team produces another row. For a `not_evaluated` assignment,
`evaluation_id`, `submitted_at`, `rubric_id`, `rubric_version`,
`evaluation_total_score`, `evaluation_max_total`, and
`criterion_marks_json` are null in JSON and empty CSV cells. The row still
carries all assignment, team, judge, and round fields.

## Privacy and provenance boundaries

- Never export `Evaluation.comments`.
- Never export judge email addresses, passwords, password hashes, session data, team submission URLs, or presentation URLs.
- The proposed export contains internal UUIDs and external IDs. It does not include display names unless PS04 requests a separately reviewed change.
- Audit metadata is not exported in version 1.0. The current model can retain audit action, actor ID/type, reason, before/after JSON, and event time, but PS04 has not specified an audit-data need.

There is no Event entity or event identifier in the current model. `round` is the available event-context field; no event field is introduced by this contract.

## Versioning and compatibility

Version 1.0 defines the field names, header order, status values, and nested criterion shape above. A compatible future version may add optional fields or optional keys to a criterion entry. Renaming/removing a field, changing a field type or nullability, changing a status meaning, or changing CSV header order requires a new major contract version and PS04 agreement.

Consumers must use `rubric_id`, `rubric_version`, and criterion UUIDs rather than assume a fixed list or order of criteria. This is what keeps the export compatible with multiple rubric versions.

## PS04 confirmation still required

1. What is the required lifecycle meaning of `submitted_at` after an evaluation is reopened and then resubmitted? The model has one nullable `submitted_at` column, but current documentation does not define whether it is cleared on reopening or replaced on resubmission. Until confirmed, the export reports only the stored value.
2. Does PS04 need audit history as a separate future export or feed? Version 1.0 exports only current assignment rows, not audit events.
3. Is JSON also a delivery format, or is it only a contract example while CSV is the sole required deliverable?
4. Is UTF-8 comma-delimited CSV acceptable, and should numeric CSV values always use `.` with two decimal places?
5. Does PS04 need a separately supplied event identifier? No such field is currently stored by PS03.
6. How should PS04 receive schema version metadata for CSV (for example, a response header or a versioned filename) if it needs machine-readable version selection?
