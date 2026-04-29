# Startitup — Project Context

> Architecture details: @docs/ARCHITECTURE.md

## Stack
- **Backend**: FastAPI, Python 3.12, SQLAlchemy 2.0 (async), Alembic, Pydantic v2, PostgreSQL
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, React Router v6, Zustand (global state), React Query (server state)
- **Testing**: pytest + pytest-asyncio + httpx (backend), Jest + React Testing Library + MSW (frontend)
- **Auth**: JWT (python-jose), bcrypt password hashing
- **DB**: PostgreSQL 16, asyncpg driver

## Commands
```bash
# Quickstart (infra only)
make up                                            # postgres + redis + backend via Docker

# Backend
cd backend && uvicorn src.main:app --reload        # dev server (port 8000)
cd backend && pytest                               # run all tests
cd backend && pytest tests/auth/ -v                # single module
cd backend && alembic upgrade head                 # apply migrations
cd backend && alembic revision --autogenerate -m "description"  # new migration

# Frontend
cd frontend && npm run dev                         # dev server (port 5173)
cd frontend && npm test                            # run tests
cd frontend && npm run build                       # production build
cd frontend && npm run lint                        # eslint (max-warnings 0)
cd frontend && npm run typecheck                   # tsc --noEmit

# Both at once
make test                                          # backend + frontend tests
make lint                                          # ruff + eslint
make typecheck                                     # mypy + tsc
```

## Conventions

### API Design
- URL paths: kebab-case (`/user-profile`, not `/userProfile`)
- JSON bodies: camelCase
- Always define Pydantic request + response schemas — never return raw dicts
- Version all endpoints: `/api/v1/...`
- Consistent error format: `{ "detail": "message", "code": "ERROR_CODE" }`

### Python
- Always `async def` for route handlers and DB operations
- Google-style docstrings
- Type hints on every function signature
- SQLAlchemy models in `app/models/`, Pydantic schemas in `app/schemas/`

### TypeScript / React
- Functional components only, no class components
- Custom hooks in `src/hooks/`, shared components in `src/components/`
- Feature-based folder structure: `src/features/auth/`, `src/features/dashboard/`
- Use React Query for all API calls — no raw fetch in components
- Tailwind only — no inline styles, no CSS modules

### Git
- Branch naming: `feature/`, `fix/`, `chore/`
- Conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`
- Never commit `.env` — update `.env.example` instead

## Project Structure
```
Startitup/
├── backend/
│   ├── src/
│   │   ├── core/          # config, database, security, middleware, redis
│   │   ├── auth/          # router, service, repository, schemas, models, deps
│   │   └── users/         # router, service, schemas
│   ├── tests/             # conftest.py + feature test modules
│   ├── alembic/           # migrations
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── features/      # auth/, dashboard/ — feature-based modules
│       ├── lib/           # axios.ts, queryClient.ts, queryKeys.ts, utils.ts
│       ├── store/         # authStore.ts, uiStore.ts (Zustand)
│       ├── router/        # index.tsx
│       └── types/         # index.ts
├── docker-compose.yml
└── Makefile
```

## Gotchas
- PostgreSQL runs on **port 5433** locally (not default 5432) — docker-compose maps 5433→5432
- Backend import root is `src/` — always `from src.auth.models import User`, not `from auth.models`
- Always run `alembic revision --autogenerate` after changing SQLAlchemy models; import new models in `alembic/env.py`
- React Query cache keys are in `src/lib/queryKeys.ts` — always use these constants, never inline strings
- JWT access token lives in Zustand (memory only); refresh token is in httpOnly cookie
- `SECRET_KEY` in `backend/.env` must be minimum 32 chars — generate with `openssl rand -hex 32`
- Frontend proxies `/api` to `http://localhost:8000` via Vite config — no CORS issues in dev
- Tailwind uses `brand-*` color scale defined in `tailwind.config.ts`
