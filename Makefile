.PHONY: help install test lint typecheck quality clean docker-up docker-down

help:
	@echo "Targets:"
	@echo "  make install      Install scanner in editable mode with dev deps"
	@echo "  make test         Run pytest"
	@echo "  make lint         Run ruff"
	@echo "  make typecheck    Run mypy"
	@echo "  make quality      Run lint + typecheck + test"
	@echo "  make backend      Start FastAPI backend"
	@echo "  make worker       Start scan worker"
	@echo "  make web          Start Next.js frontend"
	@echo "  make docker-up    Build and start full stack with Docker Compose"
	@echo "  make docker-down  Stop full stack"
	@echo "  make clean        Remove build artifacts and caches"

install:
	cd packages/scanner && python3 -m venv .venv && \
		. .venv/bin/activate && pip install -e ".[dev]"

test:
	cd packages/scanner && . .venv/bin/activate && pytest

lint:
	cd packages/scanner && . .venv/bin/activate && ruff check .

typecheck:
	cd packages/scanner && . .venv/bin/activate && mypy src

quality: lint typecheck test

backend:
	cd backend && . .venv/bin/activate && uvicorn app.main:app --port 8000

worker:
	cd backend && . .venv/bin/activate && python -m app.workers.scanner_worker

web:
	cd apps/web && npm run dev

docker-up:
	docker compose up -d --build

docker-down:
	docker compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
reset-db:
	docker compose down -v
	docker compose up -d db
	@until [ "$$(docker inspect --format '{{.State.Health.Status}}' cipherscope-db-1 2>/dev/null)" = "healthy" ]; do sleep 2; done
	cd backend && . .venv/bin/activate && alembic upgrade head