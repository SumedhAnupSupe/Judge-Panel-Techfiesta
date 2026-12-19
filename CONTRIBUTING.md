# Contributing

## Branch workflow
Start from the latest `develop`, create a focused branch, and open a PR back into `develop`.

```bash
git switch develop
git pull origin develop
git switch -c feature/short-description
```

Do not commit directly to `main` or `develop`.

## Before opening a PR
Backend: `docker compose exec backend ruff check .` and `docker compose exec backend pytest -q`.

Frontend: `docker compose exec frontend npm run typecheck`, `npm run lint`, and `npm run build`.

Also verify `docker compose up --build` works.

## PR expectations
- Target `develop` unless maintainers request otherwise.
- Explain the problem and change; link the issue.
- Include test evidence and screenshots for UI changes.
- Update docs when setup, API contracts or architecture change.
- Request at least one review from another developer.
- Resolve review conversations before merging.

## Engineering conventions
- Keep route handlers thin; business rules belong in services.
- Validate API data with Pydantic.
- Use SQLAlchemy sessions and explicit transaction boundaries.
- Never trust client-calculated totals or client-side role checks.
- Add tests for new behaviour and regression cases.
- Use Alembic migrations for schema changes.
- Never commit secrets, real judge credentials or local database files.
