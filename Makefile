.PHONY: help install test lint typecheck quality clean

help:
@echo "Targets:"
@echo "  make install     Install scanner in editable mode with dev deps"
@echo "  make test        Run pytest"
@echo "  make lint        Run ruff"
@echo "  make typecheck   Run mypy"
@echo "  make quality     Run lint + typecheck + test"
@echo "  make clean       Remove build artifacts and caches"

web:
	cd apps/web && npm run dev

backend:
	cd backend && source .venv/bin/activate && uvicorn app.main:app --port 8000

worker:
	cd backend && source .venv/bin/activate && python -m app.workers.scanner_worker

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

clean:
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
