# Development seed data

The seed dataset is synthetic and intended only for local development, demos,
and automated tests. It does not represent real judges, teams, colleges, or
submissions.

## Configure the development admin

Set these variables in your local `.env` before running the seed command:

```env
APP_ENV=development
SEED_ADMIN_NAME=TechFiesta Admin
SEED_ADMIN_EMAIL=admin@example.test
SEED_ADMIN_PASSWORD=replace-with-a-local-development-password
SEED_JUDGE_PASSWORD=replace-with-a-local-judge-password
```

The application defaults to `APP_ENV=production` when the environment is not
explicitly configured. This is intentional: the seed command fails closed and
requires `APP_ENV=development`, `dev`, or `test`.

The email and password are required. Choose your own local password; do not
commit a real `.env` file or share credentials. The seed stores only an Argon2
password hash in the `admins` table. Re-running the seed with the same email
updates the existing admin rather than creating duplicates.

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
| Admins | 1 |
| Judges | 4 |
| Problem statements | 4 |
| Teams | 6 |
| Rubrics | 2 (online and offline) |
| Criteria | 9 |
| Assignments | 8 |
| Evaluations | 5 |
| Evaluation marks | 18 |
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

The `admins` table stores the development administrator's name, unique email,
and Argon2 password hash. The four seeded judges use
`aarav.mehta@example.test`, `diya.nair@example.test`,
`kabir.shah@example.test`, and `ananya.iyer@example.test`; they all use the
`SEED_JUDGE_PASSWORD` value. The default `judge-password` is for local demos
only and must not be used outside development.
