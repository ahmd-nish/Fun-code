# Startitup — Build Progress

Last updated: 2026-04-26

---

## What Is Built

Startitup is an AI-powered mock coding interview tool. A user signs in, picks a problem from the dashboard, writes code in a Monaco editor during a timed session, submits, and receives an AI-generated evaluation report.

---

## End-to-End Flow (Working)

```
Firebase Auth (email/password)
    → POST /api/v1/auth/firebase-sync   (creates/updates User row)
    → GET  /api/v1/problems             (dashboard problem list)
    → POST /api/v1/sessions             (starts session + creates pending Report row)
    → WS   /ws/session/:id              (editor keystroke events streamed to backend)
    → POST /api/v1/sessions/:id/run     (executes code via local subprocess, stores Run row)
    → POST /api/v1/sessions/:id/end     (marks session complete, fires Celery eval task)
    → GET  /api/v1/sessions/:id/report  (frontend polls until status = "done")
```

---

## Infrastructure

| Service | Image / Build | Port | Notes |
|---------|--------------|------|-------|
| postgres | postgres:16-alpine | 5433 (host) → 5432 | Volume: `postgres_data` |
| redis | redis:7-alpine | 6379 | AOF persistence, 256 MB LRU |
| piston | ghcr.io/engineer-man/piston | 2000 | `privileged: true`; **not used on macOS ARM** |
| backend | `./backend` (development target) | 8000 | Uvicorn + watchfiles hot-reload |
| celery_worker | same image | — | Profile: `worker`; started with `--profile worker` |
| frontend | `./frontend` (development target) | 5173 | Profile: `frontend`; Vite HMR |

**Start command:**
```bash
make up                              # postgres + redis + backend
docker compose --profile worker up   # add celery worker
docker compose --profile frontend up # add frontend dev server
```

---

## Backend

### Structure (`backend/src/`)

```
config/
    settings.py       — pydantic-settings BaseSettings; ALLOWED_ORIGINS as list[str]
    database.py       — async engine, AsyncSessionFactory, get_db() dependency
    firebase.py       — firebase-admin SDK init
    redis.py          — Redis client

core/
    exceptions.py     — global exception handlers
    logging.py        — structlog JSON config
    middleware.py     — RequestID + structured request logging
    security.py       — JWT helpers (unused in favour of Firebase; kept for future)
    pagination.py     — cursor + offset pagination helpers

models/
    base.py           — TimestampMixin (created_at, updated_at)
    user.py           — User (firebase_uid PK, email, full_name, role, is_active, soft-delete)
    problem.py        — Problem (id UUID, slug unique, title, description, difficulty,
                                 constraints text, examples JSON, starter_code JSON,
                                 tags JSON, is_active)
    session.py        — Session (id UUID, user_id FK, problem_id FK, status, language,
                                  final_code, started_at, ended_at)
    run.py            — Run (id UUID, session_id FK, seq, language, code, stdin,
                              stdout, stderr, exit_code, duration_ms, ts)
    event.py          — Event (id UUID, session_id FK, seq, event_type, payload JSON, ts)
    report.py         — Report (id UUID, session_id FK unique, status enum,
                                 score_overall/correctness/efficiency/style int,
                                 strengths/improvements JSON, feedback JSON,
                                 generated_at, error_message)

repositories/
    user_repository.py      — get_by_firebase_uid, create, update
    problem_repository.py   — get_all, get_by_id, get_by_slug
    session_repository.py   — create, get_by_id, end_session, create_run,
                               create_report, get_report, create_event

schemas/
    auth.py           — FirebaseSyncRequest, UserResponse
    session.py        — SessionCreate, SessionResponse, RunRequest, RunResponse,
                         SessionEndRequest
    report.py         — ReportResponse
    users.py          — UserUpdate, UserListResponse
    common.py         — PaginatedResponse

api/v1/
    auth/router.py    — POST /firebase-sync, GET /me
    users/router.py   — GET /, GET /:id, PATCH /:id, DELETE /:id, PATCH /:id/role
    problems/router.py — GET /, GET /:slug
    sessions/router.py — POST /, GET /:id, POST /:id/run,
                          POST /:id/end, GET /:id/report
    sessions/websocket.py — WS /ws/session/:id (editor events)

agents/
    base.py           — BaseAgent (Anthropic SDK wrapper, system prompt, tool loop)
    evaluator.py      — EvaluatorAgent (scores code, returns structured JSON report)
    chat_agent.py     — ChatAgent (hint/chat assistant, unused in current flow)

worker/
    celery.py         — Celery app (broker + result: Redis)
    tasks/eval_tasks.py — evaluate_session task: loads session+runs+problem,
                           calls EvaluatorAgent, writes Report row

integrations/
    piston.py         — PistonClient with local subprocess fallback
                         PISTON_URL=local  → runs code via asyncio.create_subprocess_exec
                         PISTON_URL=<url>  → calls Piston HTTP API /api/v2/execute
```

### Key Config Values (`backend/.env`)

```
DATABASE_URL       postgresql+asyncpg://startitup:startitup@localhost:5433/startitup
REDIS_URL          redis://localhost:6379/0
PISTON_URL         local
FIREBASE_PROJECT_ID startup-c69b1
ANTHROPIC_API_KEY  sk-ant-api03-...
DEFAULT_MODEL      claude-opus-4-6
ALLOWED_ORIGINS    ["http://localhost:5173","http://localhost:3000"]
```

### Migrations

Managed with Alembic. Run from inside the backend container:

```bash
docker compose exec backend alembic revision --autogenerate -m "description"
docker compose exec backend alembic upgrade head
```

Initial migration applied. All tables created. Two Sum problem seeded via:

```bash
docker compose exec backend python scripts/seed_problems.py
```

### Known Fixes Applied

| Bug | Fix |
|-----|-----|
| `ALLOWED_ORIGINS` parse error | Changed type from `list[AnyHttpUrl]` to `list[str]` — pydantic adds trailing slash to AnyHttpUrl, breaking CORS exact-match |
| CORS failures on OPTIONS | Removed `str(o) for o in` cast in main.py; origins passed directly |
| `session.begin()` + manual commit conflict | Rewrote `get_db()` to use try/except pattern instead of `async with session.begin()` |
| `AsyncSessionLocal` ImportError in websocket | Added alias `AsyncSessionLocal = AsyncSessionFactory` in database.py |
| Missing `alembic/script.py.mako` | Created standard Alembic migration template |
| Alembic async engine error | Fixed `env.py` to use `create_async_engine(settings.async_database_url)` instead of sync URL |
| hatchling build failure in Docker | Added `[tool.hatch.build.targets.wheel] packages = ["src"]` to pyproject.toml |
| Missing Python deps in Docker image | Added `pydantic[email]`, `python-jose[cryptography]`, `passlib[bcrypt]`, `anthropic` to pyproject.toml |
| Piston self-hosted fails on macOS ARM | `clone failed: Invalid argument` — kernel namespaces unavailable in Docker Desktop on ARM |
| Public Piston API whitelist-only (Feb 2026) | Implemented local subprocess executor; set `PISTON_URL=local` |
| `docker compose restart` doesn't reload env | Must use `docker compose up -d --force-recreate backend` to apply env changes from compose file |

---

## Frontend

### Structure (`frontend/src/`)

```
features/
    auth/
        api.ts              — firebaseSync(), getMe() API calls
        hooks.ts            — useFirebaseSync, useCurrentUser
        components/
            AuthGuard.tsx   — redirects unauthenticated users to /login
        pages/
            LoginPage.tsx   — Firebase email/password sign-in form
            RegisterPage.tsx — Firebase createUserWithEmailAndPassword form

    dashboard/
        pages/
            DashboardPage.tsx — fetches problem list, renders ProblemCard grid,
                                 "Start →" links to /interview/:slug

    interview/
        components/
            ProblemPanel.tsx  — renders problem title/difficulty/description/examples/constraints
                                 (handles constraints as string or string[])
            CodeEditor.tsx    — Monaco editor (language, starter code, onChange)
            RunPanel.tsx      — displays stdout/stderr/exit_code from last run
        hooks/
            useSession.ts     — useProblems, useProblem, useCreateSession,
                                 useRunCode, useEndSession, useReport
            useEditorWebSocket.ts — streams RAW_CHANGE events to backend WS
        pages/
            InterviewPage.tsx — main 3-panel layout (problem | editor | run output)
                                 session timer, language selector, Run + End Interview buttons
            ReportPage.tsx    — polls useReport until status="done",
                                 renders score bars + strengths/improvements + feedback cards

lib/
    axios.ts          — Axios instance with Firebase token interceptor + 401 refresh
    firebase.ts       — Firebase app init
    queryClient.ts    — React Query client
    queryKeys.ts      — type-safe query key constants
    utils.ts          — cn() class helper

store/
    authStore.ts      — Zustand: Firebase user, accessToken, setUser, logout
    uiStore.ts        — Zustand: sidebar, theme, toasts

router/
    index.tsx         — React Router v6 lazy routes:
                         /           → DashboardPage (AuthGuard)
                         /interview/:problemSlug → InterviewPage (AuthGuard)
                         /report/:sessionId      → ReportPage (AuthGuard)
                         /login      → LoginPage
                         /register   → RegisterPage

types/
    index.ts          — User, Problem, ProblemDetail, Session, RunResult, Report,
                         ReportFeedbackItem interfaces

vite-env.d.ts         — /// <reference types="vite/client" /> (fixes import.meta.env TS errors)
```

### Key Patterns

- Firebase auth on client → `firebase-sync` to backend → Zustand stores Firebase user + token
- All API calls via React Query hooks in `useSession.ts`
- Axios interceptor attaches Firebase ID token to every request (auto-refreshed via `onIdTokenChanged`)
- Interview page uses a `sessionCreated` ref to prevent double session creation in React StrictMode
- `ReportPage` polls every 3 seconds until `report.status === "done"`
- Monaco editor language mapped to Piston language slug

### Known Fixes Applied

| Bug | Fix |
|-----|-----|
| `problem.constraints.map is not a function` | Backend returns constraints as newline-separated string; added `parseConstraints()` in ProblemPanel |
| `problem.examples` null crash | Added `const examples = problem.examples ?? []` |
| `import.meta.env` TypeScript error | Created `vite-env.d.ts` with vite/client reference |
| npm peer dep conflict in Docker | Added `--legacy-peer-deps` to `npm ci` in frontend Dockerfile |
| Firebase `CONFIGURATION_NOT_FOUND` | Email/Password sign-in method was disabled in Firebase Console — had to enable it manually |

---

## What Is Not Yet Built

| Feature | Notes |
|---------|-------|
| Chat/hint panel in interview | `ChatAgent` exists in backend; no frontend UI |
| Problem difficulty filter / search | Dashboard shows all problems flat |
| User profile page | `/users/:id` PATCH endpoint exists; no frontend page |
| Admin problem management UI | No CRUD UI for problems; seed script only |
| Stripe payments / subscription gating | Env vars present, no implementation |
| Email notifications | SMTP config present, `email_tasks.py` stub exists |
| End-to-end tests | No Playwright tests |
| CI/CD pipeline | No GitHub Actions workflow yet |
| Production deployment | No Nginx config, no production Dockerfile target wired up |
| Real Piston for production | Self-hosted Piston needs a Linux host (not macOS ARM); `PISTON_URL=local` is dev-only |

---

## How to Resume Development

```bash
# 1. Start infra + backend
make up

# 2. Start frontend (separate terminal)
docker compose --profile frontend up

# 3. Start celery worker (needed for report generation after interview)
docker compose --profile worker up

# 4. Open app
open http://localhost:5173
```

Migrations are already applied. The "Two Sum" problem is already seeded.

To add more problems, edit `backend/scripts/seed_problems.py` and re-run:
```bash
docker compose exec backend python scripts/seed_problems.py
```
