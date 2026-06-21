# Auto Video Creator AI — convenience commands
# Usage: make <target>

.PHONY: setup up up-cpu down logs migrate seed-voices shell-api shell-worker build clean test

setup:
	@cp -n .env.example .env || true
	@cp -n backend/.env.example backend/.env || true
	@cp -n frontend/.env.example frontend/.env || true
	@echo "Edit .env files (especially PEXELS_API_KEY, PIXABAY_API_KEY, SECRET_KEY, Postgres password) before starting."

up:
	docker compose up -d --build

up-cpu:
	docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

migrate:
	docker compose exec api alembic upgrade head

seed-voices:
	docker compose exec api python -m app.db.seed_voices

shell-api:
	docker compose exec api /bin/bash

shell-worker:
	docker compose exec worker /bin/bash

build:
	docker compose build

clean:
	docker compose down -v

test:
	docker compose exec api pytest -v
