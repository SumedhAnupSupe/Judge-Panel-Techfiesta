# PS04 evaluation export contract

- **Contract version:** 1.0 (proposed; pending PS04 confirmation)
- **Owner:** PS03 provides judge-assignment and submitted-evaluation data; PS04 consumes it for results processing.
- **Formats:** CSV and structured JSON are both required contract formats.

This document defines the data contract for BE-21. It describes the payload shape and semantics only; it does not implement an API, database field, score calculation, or delivery mechanism.

## Contract principles

- An assignment links one judge, one team, and one round. It represents an expected evaluation, whether or not the judge has started.
- Expected-assignment context and submitted score data are distinct concepts. The export may identify assignments that are not yet submitted so PS04 can determine completeness, but it must never expose draft or reopened marks as valid scores.
- Only an evaluation whose current status is `submitted` contributes evaluation details to the submitted-evaluation portion of the export.
- Team and judge records include internal UUIDs and stable external IDs.
- Criterion marks belong to the exact rubric version referenced by the evaluation.
- PS03 exports individual judge evaluations only. It does not calculate or export a final team score. The final aggregation rule and ownership must be confirmed by the PS04 stakeholders.
- Judge comments and other private or unnecessary data are excluded.

## Scope and assignment states

Within the selected round/filter scope, include every expected assignment for teams that have at least one assignment. Each assignment appears once. A team with multiple expected judges therefore has multiple assignment records. Teams without an expected assignment are outside the export scope unless PS04 explicitly requests them.

The assignment state is derived as follows:

| Assignment state | Source | Meaning |
|---|---|---|
| `not_evaluated` | Assignment exists; no Evaluation exists | The judge has not started. |
| `draft` | `Evaluation.status = draft` | Work is in progress and is not a submitted score. |
| `submitted` | `Evaluation.status = submitted` | The current evaluation is submitted and eligible for score export. |
| `reopened` | `Evaluation.status = reopened` | A previously submitted evaluation was reopened; the latest evaluation is not currently eligible for score export. |

These are export state values; `not_evaluated` is not a database enum. The database round values are `online` and `offline`.

**Score eligibility rule:** Evaluation identifiers, rubric details, criterion marks, individual total, maximum total, and submitted timestamp are included as score data only when the current evaluation state is `submitted`. For `not_evaluated`, `draft`, and `reopened`, those evaluation-detail fields are null/empty. In particular, do not export partially entered draft marks or marks from a reopened evaluation. Assignment identity and assignment state remain available to communicate expected-judge completeness.

The export is a snapshot of the latest persisted state at generation time. Rows are sorted deterministically by `team_id` ascending and then `judge_id` ascending.

## Shared field definitions

All UUIDs are serialized as canonical UUID strings. JSON represents decimal scores as JSON numbers; CSV represents them as decimal strings using a period as the decimal separator. Timestamps are ISO 8601 strings with an explicit UTC offset.

| Field | Type | Nullable | Meaning / source |
|---|---|---:|---|
| `assignment_id` | UUID string | No | Internal `Assignment.id`. |
| `assignment_external_id` | string | Yes | Stable `Assignment.external_id`; the model permits it to be absent. |
| `round` | string enum | No | `online` or `offline`. |
| `team_id` | UUID string | No | Internal `Team.id`. |
| `team_external_id` | string | No | Stable `Team.external_id`. |
| `judge_id` | UUID string | No | Internal `Judge.id`. |
| `judge_external_id` | string | No | Stable `Judge.external_id`. |
| `assignment_status` | string enum | No | One of `not_evaluated`, `draft`, `submitted`, or `reopened`. |

The following fields describe an eligible submitted evaluation. They are null/empty unless `assignment_status = submitted`.

| Field | Type | Nullable | Meaning / source |
|---|---|---:|---|
| `evaluation_id` | UUID string | Yes | Internal `Evaluation.id`. |
| `submitted_at` | ISO 8601 timestamp string | Yes | Stored `Evaluation.submitted_at`. |
| `rubric_id` | UUID string | Yes | Internal `Rubric.id` pinned by the evaluation. |
| `rubric_version` | integer | Yes | `Rubric.version`; versions are unique within a round. |
| `evaluation_total_score` | decimal | Yes | Backend-persisted individual `Evaluation.total_score`; never a final team score. |
| `evaluation_max_total` | decimal | Yes | Backend-persisted `Evaluation.max_total` for the evaluation's rubric snapshot. |
| `criterion_marks` | array / JSON | Yes | Submitted criterion marks for the exact rubric version. |

Each `criterion_marks` entry has this shape:

| Key | Type | Nullable | Meaning / source |
|---|---|---:|---|
| `criterion_id` | UUID string | No | Internal `Criterion.id`. |
| `marks` | decimal | No | Persisted `EvaluationMark.marks`. |
| `max_marks` | decimal | No | `Criterion.max_marks` for that criterion. |

A submitted evaluation should contain the marks required by the scoring/submission rules. Missing marks must not be silently converted to zero. The export must use persisted backend totals and must not trust or calculate from client-supplied totals.

## JSON export format

JSON is a supported export format, not merely an illustration of a CSV row. The top-level object contains contract metadata, the selected round, all expected assignments, and a separate collection containing only eligible submitted evaluations.

```json
{
  "contract_version": "1.0",
  "round": "online",
  "assignments": [
    {
      "assignment_id": "d6d3177b-e93d-4a49-91db-5f1a2d515651",
      "assignment_external_id": "assignment-001",
      "round": "online",
      "team_id": "1ba85512-688b-4c8a-a947-903d91544c8c",
      "team_external_id": "team-001",
      "judge_id": "ed0b9647-f40a-45c2-a073-755eb673ef55",
      "judge_external_id": "judge-001",
      "assignment_status": "submitted"
    },
    {
      "assignment_id": "7d6d3177-e93d-4a49-91db-5f1a2d515652",
      "assignment_external_id": "assignment-002",
      "round": "online",
      "team_id": "1ba85512-688b-4c8a-a947-903d91544c8c",
      "team_external_id": "team-001",
      "judge_id": "ed0b9647-f40a-45c2-a073-755eb673ef56",
      "judge_external_id": "judge-002",
      "assignment_status": "draft"
    }
  ],
  "submitted_evaluations": [
    {
      "assignment_id": "d6d3177b-e93d-4a49-91db-5f1a2d515651",
      "evaluation_id": "5c27486e-da65-4d0e-a9fc-9b959a9db9d1",
      "submitted_at": "2026-12-22T00:00:00+00:00",
      "rubric_id": "b99c749b-a57c-49a6-b0b7-c91d7d85bf16",
      "rubric_version": 1,
      "evaluation_total_score": 86.00,
      "evaluation_max_total": 100.00,
      "criterion_marks": [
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

The UUIDs are illustrative only. They do not identify fixture or production records. Every `submitted_evaluations[].assignment_id` must reference exactly one assignment in the `assignments` array whose `assignment_status` is `submitted`. No evaluation payload is emitted for draft, reopened, or not-evaluated assignments.

## CSV export format

CSV is also a supported export format. It uses UTF-8 encoding, a header row, comma delimiters, standard CSV quoting, and the following fixed header order. There is one row per expected assignment. Assignment identity/state columns are populated for every assignment; evaluation-detail columns are populated only for submitted assignments and are empty otherwise.

```text
assignment_id,assignment_external_id,round,team_id,team_external_id,judge_id,judge_external_id,assignment_status,evaluation_id,submitted_at,rubric_id,rubric_version,evaluation_total_score,evaluation_max_total,criterion_marks_json
```

Representative submitted row:

```csv
d6d3177b-e93d-4a49-91db-5f1a2d515651,assignment-001,online,1ba85512-688b-4c8a-a947-903d91544c8c,team-001,ed0b9647-f40a-45c2-a073-755eb673ef55,judge-001,submitted,5c27486e-da65-4d0e-a9fc-9b959a9db9d1,2026-12-22T00:00:00+00:00,b99c749b-a57c-49a6-b0b7-c91d7d85bf16,1,86.00,100.00,"[{""criterion_id"":""62a27c56-3ad6-4fc1-baf0-2f838184f6c6"",""marks"":22.00,""max_marks"":25.00}]"
```

Representative draft row (evaluation-detail columns are empty):

```csv
7d6d3177-e93d-4a49-91db-5f1a2d515652,assignment-002,online,1ba85512-688b-4c8a-a947-903d91544c8c,team-001,ed0b9647-f40a-45c2-a073-755eb673ef56,judge-002,draft,,,,,,,
```

The JSON and CSV formats carry equivalent assignment and submitted-evaluation information. The CSV `criterion_marks_json` cell contains a JSON array encoded as a quoted CSV field. CSV escaping must follow standard CSV rules.

## Lifecycle and score availability

- **Not evaluated:** Export the expected assignment and `not_evaluated` state. Do not emit evaluation details.
- **Draft:** Export the expected assignment and `draft` state only. Do not export partially entered marks, evaluation totals, or rubric details.
- **Reopened:** Export the expected assignment and `reopened` state only. Do not export the previously submitted or currently edited marks as an eligible score.
- **Submitted:** Export the assignment and its latest persisted submitted evaluation, including rubric version, criterion marks, individual total, maximum total, and submission timestamp.
- **Resubmitted:** Export only the latest submitted state. Earlier drafts/submissions/reopenings are not duplicate current rows; their history belongs in audit records.

PS04 must not treat an assignment in `not_evaluated`, `draft`, or `reopened` state as having a valid submitted score. Whether the final team score is withheld until every expected judge has submitted is a proposed PS04 consumption rule and requires confirmation by PS04. PS03 does not define an aggregation formula or export a final team-score field.

## Privacy, provenance, and audit boundaries

Never export:
- `Evaluation.comments`;
- judge email addresses, passwords, password hashes, or session data;
- team submission URLs or presentation URLs; or
- audit actor details or private audit payloads in contract version 1.0.

The export contains only the identifiers and score information defined above. Audit history may retain actor, action, previous/new values, reopening reason, and timestamp in the PS03 audit model, but it is not part of this export contract unless PS04 requests a separately reviewed extension.

There is no Event entity or event identifier in the current model. `round` is the available event-context field; this contract does not invent an event identifier.

## Versioning and compatibility

Contract version 1.0 defines field names, types, nullability, CSV header order, assignment states, and the nested criterion shape. Compatible additions may add optional fields or optional criterion keys. Renaming/removing fields, changing types or nullability, changing state semantics, or changing CSV header order requires a new major contract version and agreement with PS04.

Consumers must use `rubric_id`, `rubric_version`, and criterion UUIDs rather than assume a fixed list or order of criteria.

## Decisions requiring PS04 confirmation

The following points are explicitly provisional and must be confirmed with the PS04 team before BE-21 implementation is treated as the final integration agreement:

1. **Final score ownership and aggregation:** Confirm that PS04 calculates the final team score and specify the aggregation rule there. PS03 exports individual submitted evaluations only.
2. **Completion rule:** Confirm whether the final team score must remain unavailable until every expected judge assignment is submitted.
3. **Resubmission timestamp:** Confirm whether reopening clears `submitted_at` and whether resubmission replaces it with the latest submission timestamp. Until decided, export the currently persisted value for submitted evaluations.
4. **Audit feed:** Confirm whether audit history is needed as a separate export/feed. It is excluded from version 1.0.
5. **CSV numeric formatting:** Confirm that decimal values use a period and a fixed two-decimal representation.
6. **Version metadata transport:** Confirm how consumers should identify the contract version for CSV (for example, a versioned filename or response metadata).
7. **Round/filter scope:** Confirm whether consumers request one round per export or may request both rounds together. The `round` field remains present on every assignment either way.
