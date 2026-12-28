# Database migrations

The backend schema is managed exclusively through Alembic. Do not use
`Base.metadata.create_all()` to initialize application databases.

## Apply migrations

Run from the `backend/` directory:

```bash
alembic upgrade head
```

The Docker Compose backend runs this command before starting the API.

## Inspect migration state

```bash
alembic current
alembic history
```

## Roll back

To roll back the latest revision:

```bash
alembic downgrade -1
```

To roll back the schema to the scaffold baseline:

```bash
alembic downgrade 0001_initial
```

To remove the schema created by the domain migration (development/test databases only):

```bash
alembic downgrade base
```

Then re-apply it with `alembic upgrade head`.

## Existing scaffold databases

Revision `0001_initial` is an empty baseline that may already be recorded in
local databases. The domain schema is therefore introduced in a new revision,
`0002_domain_schema`, rather than rewriting the baseline. Existing databases
can safely run `alembic upgrade head`.

## Schema rules

PostgreSQL enforces foreign keys, unique external IDs, one assignment per
team/judge/round, one evaluation per assignment, one mark per evaluation/
criterion, unique rubric versions per round, enum-backed round/status/action
values, positive rubric versions and criterion maxima, non-negative mark and
total values, and positive evaluation maximum totals.

Cross-row rules (for example, a mark not exceeding its criterion maximum and
an evaluation rubric matching its assignment round) require transactional
service validation; ordinary SQL CHECK constraints cannot safely reference
other rows. Those rules must be validated by the backend when evaluation and
assignment services are implemented.
