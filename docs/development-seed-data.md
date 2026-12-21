# Development seed data

The seed dataset is synthetic and intended only for local development, demos,
and automated tests. It does not represent real judges, teams, colleges, or
submissions.

## Run it

From the repository root with the development database running:

```bash
docker compose up -d db
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend python -m app.seed
```

If running the backend directly, execute from `backend/`:

```bash
alembic upgrade head
python -m app.seed
```

The command uses the configured `DATABASE_URL` and accepts only
`APP_ENV=development`, `dev`, or `test`. It refuses to run when the
application environment is configured as production or another non-development
environment.

## Seed contents

| Entity | Count |
|---|---:|
| Judges | 4 |
| Problem statements | 4 |
| Teams | 6 |
| Rubrics | 2 (online and finale) |
| Criteria | 9 |
| Assignments | 8 |
| Evaluations | 5 |
| Evaluation marks | 19 |
| Audit events | 5 |

The assignments intentionally cover multiple states:
- No evaluation row: not started.
- Draft evaluation.
- Submitted evaluation.
- Reopened evaluation.

All fixture UUIDs and external IDs are stable. The command uses SQLAlchemy
`Session.merge()` with deterministic primary keys, so repeated runs update
the same fixture rows rather than adding duplicates. The seed operation runs
inside one database transaction; a failure rolls back the complete run.

## Development-only accounts

The current domain schema has a `judges` table but no admin/account table and
no password field. This seed creates synthetic judge domain records only; it
does not create login credentials or store passwords. Admin and judge login
accounts must be seeded when the authentication/account model is implemented
under BE-04. Do not treat these fixture judge records as authenticated users.

All example emails use the reserved `.test` domain and all URLs point to
`example.test`; they are placeholders, not working external services.
