# TechFiesta 27 — Judge Scoring & Evaluation Portal

A standalone judge scoring and evaluation portal for TechFiesta 27 (PS03).

**Current stage:** backend foundation and PS03 judge evaluation workflows are implemented; the frontend remains a lightweight scaffold.

## Stack
- Backend: Python 3.12, FastAPI, Pydantic, SQLAlchemy 2, Alembic
- Frontend: React, TypeScript, Vite, React Router, TanStack Query
- Database: PostgreSQL 16
- Development: Docker Compose
- Quality: Pytest, Ruff, TypeScript, ESLint, GitHub Actions

## Quick start
Requirements: Docker Engine and Docker Compose plugin.

```bash
git clone https://github.com/SumedhAnupSupe/Judge-Panel-Techfiesta.git
cd Judge-Panel-Techfiesta
cp .env.example .env
docker compose up --build
```

Open frontend http://localhost:5173, API http://localhost:8000, Swagger http://localhost:8000/docs.

The backend includes basic demo authentication for existing admin and judge records. See [backend authentication setup](docs/authentication.md). The backend includes rubric management, judge scoring, evaluation monitoring, and PS04 exports. See [the evaluation workflow guide](docs/evaluation-workflows.md).

## Common commands
```bash
docker compose up --build
docker compose logs -f backend frontend db
docker compose down
docker compose down -v # DELETES local PostgreSQL data
docker compose exec backend pytest -q
docker compose exec backend ruff check .
docker compose exec backend alembic upgrade head
docker compose exec frontend npm run typecheck
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
```

## Branches
- `main`: stable project state
- `develop`: shared integration branch
- `feature/*`, `fix/*`, `chore/*`, `docs/*`: short-lived branches from develop

All changes go through pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/architecture.md](docs/architecture.md).
