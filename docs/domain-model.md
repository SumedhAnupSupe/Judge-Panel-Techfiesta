# Backend domain model — PS03

This document records the foundational persistence model for BE-01. It describes the entities and invariants that later API, migration, authentication, and scoring issues must preserve.

## Entity relationship diagram

```mermaid
erDiagram
    JUDGES ||--o{ ASSIGNMENTS : receives
    TEAMS ||--o{ ASSIGNMENTS : evaluated_in
    PROBLEM_STATEMENTS ||--o{ TEAMS : describes
    ASSIGNMENTS ||--o| EVALUATIONS : has
    RUBRICS ||--o{ CRITERIA : defines
    RUBRICS ||--o{ EVALUATIONS : version_used
    EVALUATIONS ||--o{ EVALUATION_MARKS : contains
    CRITERIA ||--o{ EVALUATION_MARKS : scored_as
    EVALUATIONS ||--o{ EVALUATION_AUDIT : records

    JUDGES {
        uuid id PK
        string external_id UK
        string name
        string email UK
    }
    TEAMS {
        uuid id PK
        string external_id UK
        string name
        string college
        string domain
        uuid problem_statement_id FK
        string submission_url
        string presentation_url
    }
    PROBLEM_STATEMENTS {
        uuid id PK
        string external_id UK
        string title
        text description
    }
    ASSIGNMENTS {
        uuid id PK
        string external_id UK
        uuid team_id FK
        uuid judge_id FK
        enum round
    }
    RUBRICS {
        uuid id PK
        enum round
        integer version
        enum status
        datetime effective_at
        datetime frozen_at
    }
    CRITERIA {
        uuid id PK
        uuid rubric_id FK
        string name
        text description
        decimal max_marks
        integer order_index
        boolean is_active
    }
    EVALUATIONS {
        uuid id PK
        uuid assignment_id FK_UK
        uuid rubric_id FK
        enum status
        decimal total_score
        decimal max_total
        text comments
        datetime submitted_at
    }
    EVALUATION_MARKS {
        uuid id PK
        uuid evaluation_id FK
        uuid criterion_id FK
        decimal marks
    }
    EVALUATION_AUDIT {
        uuid id PK
        uuid evaluation_id FK
        uuid actor_id
        enum actor_type
        enum action
        text reason
        json old_values
        json new_values
        datetime created_at
    }
```

## Enumerations

| Enum | Values | Meaning |
|---|---|---|
| `EvaluationRound` | `online`, `offline` | The two independently configured judging rounds. |
| `RubricStatus` | `draft`, `active`, `frozen` | A draft rubric is configurable, an active rubric is ready for final preparation, and a frozen rubric is immutable to application workflows. |
| `EvaluationStatus` | `draft`, `submitted`, `reopened` | `not_started` is represented by an assignment with no evaluation row. |
| `AuditActorType` | `admin`, `judge`, `system` | Principal responsible for an audit event. |
| `AuditAction` | `draft_saved`, `submitted`, `reopened`, `resubmitted`, `marks_updated` | Evaluation lifecycle event. |

## Integrity rules

1. An assignment identifies exactly one judge, one team, and one round. The database enforces uniqueness across `(team_id, judge_id, round)`.
2. An assignment has zero or one evaluation. No evaluation row means **Not started**; this avoids creating placeholder evaluations for every expected assignment.
3. An evaluation references one specific rubric row, not merely a round. That row's version is therefore retained even if a later rubric version is created.
4. A rubric version is unique within its round. Online and offline versions are independent.
5. A criterion belongs to one rubric. Its maximum must be positive and its display order non-negative. Deactivation is represented by `is_active = false`; historical criteria should not be physically deleted once used.
6. An evaluation has at most one mark per criterion. Marks are non-negative at the database layer; the scoring service must additionally enforce the criterion maximum and verify that the criterion belongs to the evaluation's exact rubric.
7. `total_score` and `max_total` are persisted snapshots for ranking/export. The scoring service recalculates both from the rubric and marks; client-supplied totals are never trusted.
8. Submitted evaluations are made read-only by the service/authorization layer. Reopening requires an admin reason and an audit event; database models alone do not implement this workflow.
9. Audit rows are append-only through application APIs. `actor_id` is a UUID for the authenticated principal; it intentionally has no FK until the separate authentication/account model is introduced.
10. Foreign keys use restrictive deletion semantics so judges, teams, rubrics, evaluations, marks, and audit history cannot be accidentally removed while referenced.

## Indexing

- Unique indexes/constraints: judge external ID, team external ID, optional problem-statement external ID, assignment external ID, rubric `(round, version)`, assignment `(team_id, judge_id, round)`, evaluation `assignment_id`, and mark `(evaluation_id, criterion_id)`.
- Query indexes: assignments by `(judge_id, round)` and `(team_id, round)`; rubrics by `(round, status)`; evaluations by status; criteria by `(rubric_id, order_index)`; marks by criterion; audit events by `(evaluation_id, created_at)`.

## Boundaries and follow-up work

- Judge/team/problem-statement records are local mirrors with stable external IDs for later integration. Passwords and session data belong to the authentication issue, not the `judges` table.
- `submission_url` and `presentation_url` hold the team submission/PPT context shown to a judge.
- BE-02 owns Alembic schema migrations and database-level migration verification. This issue supplies the metadata that Alembic will migrate.
- API services must enforce rubric freeze/version consistency, judge assignment ownership, score upper bounds, submission locking, and audit append-only behavior. These are not guaranteed by ORM relationships alone.
