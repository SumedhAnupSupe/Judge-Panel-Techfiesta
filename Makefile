.PHONY: up down logs test lint frontend-check migrate

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

test:
	docker compose exec backend pytest -q

lint:
	docker compose exec backend ruff check .

frontend-check:
	docker compose exec frontend npm run typecheck
	docker compose exec frontend npm run lint
	docker compose exec frontend npm run build

migrate:
	docker compose exec backend alembic upgrade head
