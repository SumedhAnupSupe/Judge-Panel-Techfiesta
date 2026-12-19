# Development guide

## Prerequisites
- Git
- Docker Engine
- Docker Compose plugin

Host Python and Node.js are not required when using the containers.

## First-time setup
```bash
git clone https://github.com/SumedhAnupSupe/Judge-Panel-Techfiesta.git
cd Judge-Panel-Techfiesta
cp .env.example .env
docker compose up --build
```

Open frontend at http://localhost:5173 and API docs at http://localhost:8000/docs.

## Daily workflow
```bash
git switch develop
git pull origin develop
git switch -c feature/short-description
# Make changes, then:
git add .
git commit -m "feat: describe the change"
git push -u origin feature/short-description
```

Open a pull request from your feature branch into `develop`.

## Useful commands
```bash
docker compose up --build
docker compose logs -f
docker compose down
docker compose down -v  # Deletes local PostgreSQL volume and data
docker compose exec backend pytest -q
docker compose exec backend ruff check .
docker compose exec backend alembic upgrade head
docker compose exec frontend npm run typecheck
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
```

## Environment
Copy `.env.example` to `.env`. Example credentials are for local development only. Never reuse them in a deployed environment or commit a real `.env` file.

## Database migrations
```bash
docker compose exec backend alembic revision --autogenerate -m "describe schema change"
docker compose exec backend alembic upgrade head
```
Review generated migration files before committing. Autogeneration is a helper, not a substitute for reviewing SQL and data impact.

## Resetting local data
`docker compose down -v` permanently deletes local PostgreSQL data. Use only when you intentionally want a clean database.
