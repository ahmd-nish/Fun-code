.PHONY: help up down logs backend frontend db-shell redis-shell migrate migrate-new test-backend test-frontend test lint typecheck

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Docker ────────────────────────────────────────────────────────────────────
up:  ## Start postgres + redis + backend
	docker compose up -d postgres redis backend

down:  ## Stop all containers
	docker compose down

logs:  ## Follow backend logs
	docker compose logs -f backend

# ── Database ──────────────────────────────────────────────────────────────────
db-shell:  ## Open psql shell
	docker compose exec postgres psql -U startitup -d startitup

redis-shell:  ## Open redis-cli
	docker compose exec redis redis-cli

migrate:  ## Apply all pending migrations
	cd backend && alembic upgrade head

migrate-new:  ## Create a new migration (usage: make migrate-new msg="add users table")
	cd backend && alembic revision --autogenerate -m "$(msg)"

migrate-history:  ## Show migration history
	cd backend && alembic history

# ── Dev servers ───────────────────────────────────────────────────────────────
backend:  ## Run backend dev server locally
	cd backend && uvicorn src.main:app --reload --port 8000

frontend:  ## Run frontend dev server locally
	cd frontend && npm run dev

# ── Testing ───────────────────────────────────────────────────────────────────
test-backend:  ## Run backend tests
	cd backend && pytest

test-frontend:  ## Run frontend tests
	cd frontend && npm test

test:  ## Run all tests
	$(MAKE) test-backend test-frontend

# ── Code quality ──────────────────────────────────────────────────────────────
lint:  ## Lint both backend and frontend
	cd backend && ruff check .
	cd frontend && npm run lint

typecheck:  ## Type-check both backend and frontend
	cd backend && mypy src/
	cd frontend && npm run typecheck

# ── Setup ─────────────────────────────────────────────────────────────────────
install-backend:  ## Install backend dependencies
	cd backend && pip install -e ".[dev]"

install-frontend:  ## Install frontend dependencies
	cd frontend && npm install

install:  ## Install all dependencies
	$(MAKE) install-backend install-frontend
