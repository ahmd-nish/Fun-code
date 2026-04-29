# Startitup — System Architecture

> Deep research-backed architecture for a production-grade FastAPI + PostgreSQL + React application.
> Designed for: correctness, scalability, developer velocity, and operational resilience.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Backend Architecture](#2-backend-architecture)
3. [Frontend Architecture](#3-frontend-architecture)
4. [Database Layer](#4-database-layer)
5. [Caching Layer (Redis)](#5-caching-layer-redis)
6. [Authentication & Security](#6-authentication--security)
7. [API Design Standards](#7-api-design-standards)
8. [Background Tasks](#8-background-tasks)
9. [Error Handling](#9-error-handling)
10. [Testing Strategy](#10-testing-strategy)
11. [Infrastructure & Docker](#11-infrastructure--docker)
12. [Observability](#12-observability)
13. [CI/CD Pipeline](#13-cicd-pipeline)
14. [Key Architecture Decisions (ADRs)](#14-key-architecture-decisions)

---

## 1. System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                          Client Layer                           │
│  React 18 + TypeScript + Vite                                   │
│  Tailwind CSS │ React Router v6 │ React Query │ Zustand         │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTPS / REST + JSON
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                        API Gateway / Proxy                      │
│  Nginx (production) │ Caddy (alternative)                       │
│  - TLS termination   - Rate limiting   - Static file serving    │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                        Backend Layer                            │
│  FastAPI (async) + Uvicorn + Gunicorn                           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │  Router  │ │ Service  │ │   Repo   │ │   Middleware      │   │
│  │ (HTTP)   │→│(Business)│→│  (Data)  │ │ Auth/CORS/Logger  │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
└──────────────┬──────────────────────┬───────────────────────────┘
               │                      │
┌──────────────▼──────┐  ┌────────────▼────────────────────────┐
│   PostgreSQL 16      │  │   Redis 7                           │
│   Primary DB         │  │   Cache │ Sessions │ Rate Limiter   │
│   + Read Replica     │  │                                     │
└──────────────────────┘  └─────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────────────────┐
│   Background Workers                                             │
│   Celery + Redis Broker │ Beat Scheduler                        │
└─────────────────────────────────────────────────────────────────┘
```

### Core Principles (from 12-Factor App)
- **Stateless processes** — no in-memory session state; everything in Redis/DB
- **Config in environment** — no secrets in code, all via `.env`
- **Disposability** — fast startup, graceful shutdown
- **Dev/prod parity** — identical Docker setup across all environments
- **Logs as streams** — structured JSON to stdout, aggregated externally

---

## 2. Backend Architecture

### 2.1 Folder Structure

Domain-driven design: every feature is a self-contained module with its own router, schemas, models, service, repository, and exceptions.

```
backend/
├── src/
│   ├── auth/
│   │   ├── router.py          # HTTP endpoints
│   │   ├── schemas.py         # Pydantic request/response models
│   │   ├── models.py          # SQLAlchemy ORM model
│   │   ├── service.py         # Business logic (no HTTP, no DB)
│   │   ├── repository.py      # DB queries only
│   │   ├── dependencies.py    # FastAPI Depends() functions
│   │   ├── exceptions.py      # Domain-specific exceptions
│   │   ├── constants.py       # Magic values, enums
│   │   └── utils.py           # Pure helper functions
│   │
│   ├── users/                 # Same structure as auth/
│   ├── [feature]/             # Each feature is identical structure
│   │
│   ├── core/                  # Cross-cutting infrastructure
│   │   ├── config.py          # pydantic-settings BaseSettings
│   │   ├── database.py        # Async engine, session factory
│   │   ├── redis.py           # Redis client factory
│   │   ├── security.py        # JWT encode/decode, password hashing
│   │   ├── middleware.py      # Custom ASGI middleware
│   │   ├── exceptions.py      # Global exception handlers
│   │   ├── pagination.py      # Cursor + offset pagination
│   │   └── logging.py         # Structured JSON logger setup
│   │
│   └── main.py                # FastAPI app factory
│
├── tests/
│   ├── conftest.py            # Shared fixtures
│   ├── auth/
│   │   └── test_router.py
│   └── users/
│       └── test_service.py
│
├── alembic/
│   ├── versions/
│   └── env.py
│
├── pyproject.toml
├── .env.example
└── Dockerfile
```

### 2.2 The Three-Layer Pattern

Every feature follows the same three-layer architecture:

```
HTTP Request
    ↓
[Router] — validates HTTP, calls service, returns HTTP response
    ↓
[Service] — business logic, orchestrates multiple repos/external calls
    ↓
[Repository] — DB access only, no business logic
    ↓
[Database]
```

#### Router (HTTP layer)
```python
# src/auth/router.py
router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    # No business logic here — delegate to service
    return await auth_service.register(db, data)
```

#### Service (Business layer)
```python
# src/auth/service.py
class AuthService:
    async def register(self, db: AsyncSession, data: UserCreate) -> User:
        if await user_repo.get_by_email(db, data.email):
            raise EmailAlreadyExists()
        hashed = security.hash_password(data.password)
        return await user_repo.create(db, email=data.email, hashed_password=hashed)
```

#### Repository (Data layer)
```python
# src/auth/repository.py
class UserRepository:
    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def create(self, db: AsyncSession, **kwargs) -> User:
        user = User(**kwargs)
        db.add(user)
        await db.flush()  # Get ID without committing
        return user

user_repo = UserRepository()  # Module-level singleton
```

### 2.3 Application Factory

```python
# src/main.py
def create_app() -> FastAPI:
    app = FastAPI(
        title="Startitup API",
        version="1.0.0",
        openapi_url="/api/openapi.json" if settings.ENV != "production" else None,
    )

    # Middleware (order matters — outermost executes first)
    app.add_middleware(RequestIDMiddleware)        # Inject X-Request-ID
    app.add_middleware(StructuredLoggingMiddleware) # Log every request/response
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Global exception handlers
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)

    # Routers
    app.include_router(auth.router)
    app.include_router(users.router)

    # Lifecycle
    @app.on_event("startup")
    async def startup():
        await init_db()
        await init_redis()

    return app

app = create_app()
```

### 2.4 Configuration

```python
# src/core/config.py
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

    ENV: Literal["local", "staging", "production"] = "local"

    # Database
    DATABASE_URL: PostgresDsn
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30

    # Redis
    REDIS_URL: RedisDsn

    # Auth
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # App
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173"]
    API_RATE_LIMIT: str = "100/minute"

settings = Settings()
```

---

## 3. Frontend Architecture

### 3.1 Folder Structure

Feature-based organisation: each feature owns all its code.

```
frontend/
├── src/
│   ├── features/              # Feature modules (vertical slices)
│   │   ├── auth/
│   │   │   ├── components/    # Feature-scoped components
│   │   │   ├── hooks/         # useLogin, useRegister, useCurrentUser
│   │   │   ├── pages/         # LoginPage, RegisterPage
│   │   │   ├── schemas.ts     # Zod validation schemas
│   │   │   └── index.ts       # Public API of this feature
│   │   │
│   │   └── [feature]/         # Each feature identical structure
│   │
│   ├── components/            # Shared UI components (no data fetching)
│   │   ├── ui/                # Primitives: Button, Input, Badge, Avatar
│   │   ├── layout/            # AppShell, Sidebar, Header, PageWrapper
│   │   └── feedback/          # Toast, ErrorBoundary, LoadingSpinner, EmptyState
│   │
│   ├── lib/
│   │   ├── api.ts             # Axios instance with interceptors
│   │   ├── queryClient.ts     # React Query client config
│   │   ├── queryKeys.ts       # Type-safe query key factory
│   │   └── utils.ts           # Pure utility functions
│   │
│   ├── stores/                # Zustand (global UI state ONLY)
│   │   ├── authStore.ts       # Auth user session
│   │   └── uiStore.ts         # Sidebar open/close, theme, toasts
│   │
│   ├── router/
│   │   ├── index.tsx          # Root router definition
│   │   ├── ProtectedRoute.tsx # Redirect to login if unauthenticated
│   │   └── routes.ts          # Route constants (no magic strings)
│   │
│   ├── types/                 # Global TypeScript types
│   │   ├── api.ts             # API response types
│   │   └── models.ts          # Domain model interfaces
│   │
│   └── main.tsx
│
├── public/
├── vite.config.ts
├── tailwind.config.ts
├── tsconfig.json
└── Dockerfile
```

### 3.2 API Layer

```typescript
// src/lib/api.ts — single Axios instance, handles token refresh
const api = axios.create({ baseURL: import.meta.env.VITE_API_URL });

// Attach access token to every request
api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Handle 401 — attempt token refresh, then retry
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401 && !error.config._retry) {
      error.config._retry = true;
      try {
        const { accessToken } = await refreshAccessToken();
        useAuthStore.getState().setAccessToken(accessToken);
        error.config.headers.Authorization = `Bearer ${accessToken}`;
        return api(error.config); // retry original request
      } catch {
        useAuthStore.getState().logout();
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);
```

### 3.3 Query Key Factory (Type-Safe)

```typescript
// src/lib/queryKeys.ts
export const queryKeys = {
  auth: {
    me: () => ["auth", "me"] as const,
  },
  users: {
    all: () => ["users"] as const,
    lists: () => ["users", "list"] as const,
    list: (filters: UserFilters) => ["users", "list", filters] as const,
    details: () => ["users", "detail"] as const,
    detail: (id: string) => ["users", "detail", id] as const,
  },
} as const;
```

### 3.4 Feature Hook Pattern

```typescript
// src/features/users/hooks/useUser.ts
export function useUser(id: string) {
  return useQuery({
    queryKey: queryKeys.users.detail(id),
    queryFn: () => api.get<User>(`/users/${id}`).then(r => r.data),
    staleTime: 5 * 60 * 1000,  // 5 min — users don't change often
  });
}

// src/features/users/hooks/useUpdateUser.ts
export function useUpdateUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UserUpdate }) =>
      api.patch<User>(`/users/${id}`, data).then(r => r.data),
    onSuccess: (user) => {
      // Update both the list and the detail cache
      queryClient.invalidateQueries({ queryKey: queryKeys.users.lists() });
      queryClient.setQueryData(queryKeys.users.detail(user.id), user);
    },
  });
}
```

### 3.5 Route Protection

```typescript
// src/router/ProtectedRoute.tsx
export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { user, isLoading } = useCurrentUser();
  const location = useLocation();

  if (isLoading) return <PageLoader />;
  if (!user) return <Navigate to="/login" state={{ from: location }} replace />;
  return <>{children}</>;
}
```

---

## 4. Database Layer

### 4.1 Connection Setup

```python
# src/core/database.py
engine = create_async_engine(
    str(settings.DATABASE_URL),
    pool_size=settings.DB_POOL_SIZE,        # Persistent connections
    max_overflow=settings.DB_MAX_OVERFLOW,  # Burst connections
    pool_timeout=settings.DB_POOL_TIMEOUT,  # Wait for connection
    pool_pre_ping=True,                     # Validate before using
    echo=settings.ENV == "local",           # SQL logging in dev only
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,  # Critical: access attrs after commit
    autoflush=False,         # Manual flush control
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

### 4.2 Base Model — Consistent Columns Across All Tables

```python
# src/core/database.py
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

class Base(DeclarativeBase, TimestampMixin):
    # Naming conventions — critical for Alembic autogenerate
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
    })
```

### 4.3 Model Patterns

```python
# src/users/models.py
class User(Base, SoftDeleteMixin):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    email: Mapped[str] = mapped_column(
        String(320), unique=True, index=True, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(String(60), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), default=UserRole.USER, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships — always define lazy="raise" to catch N+1 early
    posts: Mapped[list["Post"]] = relationship(
        back_populates="author",
        lazy="raise",  # Forces explicit eager loading
        cascade="all, delete-orphan",
    )
```

### 4.4 Pagination — Cursor-Based for Large Tables

```python
# src/core/pagination.py
class CursorPage(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: str | None    # Base64-encoded last ID
    has_more: bool
    total: int | None = None   # Expensive — only compute when needed

async def paginate_cursor(
    db: AsyncSession,
    query: Select,
    cursor: str | None,
    limit: int = 20,
) -> CursorPage:
    if cursor:
        cursor_id = decode_cursor(cursor)
        query = query.where(Model.id < cursor_id)
    query = query.order_by(Model.id.desc()).limit(limit + 1)
    result = await db.execute(query)
    items = result.scalars().all()
    has_more = len(items) > limit
    return CursorPage(
        items=items[:limit],
        next_cursor=encode_cursor(items[limit - 1].id) if has_more else None,
        has_more=has_more,
    )
```

---

## 5. Caching Layer (Redis)

### 5.1 Cache Strategy Per Resource

| Resource | Strategy | TTL | Invalidation |
|---|---|---|---|
| User profile | Cache-aside | 5 min | On update |
| List queries | Cache-aside | 1 min | On create/delete |
| Auth tokens (refresh) | Write-through | 30 days | On logout |
| Rate limit counters | Write-through | 1 min rolling | Auto-expire |
| Session data | Write-through | 30 min | On logout |

### 5.2 Cache Client

```python
# src/core/redis.py
redis_client: Redis | None = None

async def get_redis() -> Redis:
    return redis_client  # Injected via FastAPI Depends()

# Cache decorator for service methods
def cache(prefix: str, ttl: int):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            key = f"{prefix}:{hash(str(kwargs))}"
            cached = await redis.get(key)
            if cached:
                return json.loads(cached)
            result = await func(*args, **kwargs)
            await redis.setex(key, ttl, json.dumps(result))
            return result
        return wrapper
    return decorator
```

### 5.3 Rate Limiting

```python
# src/core/middleware.py — using slowapi
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address, storage_uri=str(settings.REDIS_URL))

# Per-endpoint rate limits
@router.post("/auth/login")
@limiter.limit("10/minute")  # Aggressive limit on auth endpoints
async def login(request: Request, data: LoginRequest):
    ...
```

---

## 6. Authentication & Security

### 6.1 JWT — Dual Token Strategy

```
Login → returns { accessToken (30min), refreshToken (30 days) }
        accessToken stored in memory (Zustand)   ← XSS-safe
        refreshToken stored in httpOnly cookie    ← CSRF-safe
```

```python
# src/core/security.py
def create_access_token(user_id: UUID) -> str:
    return jwt.encode(
        {"sub": str(user_id), "exp": utcnow() + timedelta(minutes=30), "type": "access"},
        settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM
    )

def create_refresh_token(user_id: UUID) -> str:
    # Store refresh token hash in DB — enables revocation
    token = secrets.token_urlsafe(64)
    # Save hash(token) in refresh_tokens table
    return token
```

### 6.2 Permission System

```python
# src/auth/dependencies.py
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id = UUID(payload["sub"])
    except (JWTError, ValueError):
        raise InvalidToken()
    user = await user_repo.get_by_id(db, user_id)
    if not user or user.is_deleted:
        raise UserNotFound()
    return user

def require_role(*roles: UserRole):
    async def check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise InsufficientPermissions()
        return current_user
    return check

# Usage
@router.delete("/admin/users/{id}")
async def delete_user(admin: User = Depends(require_role(UserRole.ADMIN))):
    ...
```

---

## 7. API Design Standards

### 7.1 URL Structure

```
/api/v1/{resource}              GET (list), POST (create)
/api/v1/{resource}/{id}         GET, PUT (replace), PATCH (partial), DELETE
/api/v1/{resource}/{id}/{sub}   Nested resources

# Query params for filtering/sorting/pagination
GET /api/v1/users?role=admin&sort=-created_at&cursor=xxx&limit=20
```

### 7.2 Consistent Response Envelopes

```python
# Success — single resource
{ "data": { "id": "...", ... } }

# Success — list
{
  "data": [...],
  "meta": { "total": 100, "next_cursor": "xxx", "has_more": true }
}

# Error
{
  "error": {
    "code": "USER_NOT_FOUND",
    "message": "No user with id abc123",
    "details": {}   # Optional: field-level validation errors
  }
}
```

### 7.3 HTTP Status Codes (Used Consistently)

| Status | When |
|---|---|
| 200 | Successful GET, PATCH, PUT |
| 201 | Successful POST (resource created) |
| 204 | Successful DELETE (no body) |
| 400 | Validation error, bad request format |
| 401 | Missing or invalid auth token |
| 403 | Authenticated but insufficient permission |
| 404 | Resource not found |
| 409 | Conflict (duplicate email, etc.) |
| 422 | Unprocessable entity (Pydantic validation) |
| 429 | Rate limit exceeded |
| 500 | Unexpected server error |

---

## 8. Background Tasks

### 8.1 Decision: When to Use What

| Scenario | Solution |
|---|---|
| < 500ms, fire-and-forget, no retry needed | FastAPI `BackgroundTasks` |
| > 500ms, needs retry on failure | Celery task |
| Needs scheduling (cron) | Celery Beat |
| CPU-intensive (image processing, PDF) | Celery with dedicated worker |
| Real-time notifications | WebSocket + Redis Pub/Sub |

### 8.2 Celery Setup

```python
# src/worker/celery.py
celery_app = Celery(
    "startitup",
    broker=str(settings.REDIS_URL),
    backend=str(settings.REDIS_URL),
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    task_acks_late=True,           # ACK only after task completes
    worker_prefetch_multiplier=1,  # One task at a time per worker
    task_reject_on_worker_lost=True,
)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_welcome_email(self, user_id: str):
    try:
        # ... send email
    except Exception as exc:
        raise self.retry(exc=exc)
```

---

## 9. Error Handling

### 9.1 Domain Exceptions Per Module

```python
# src/users/exceptions.py
class UserNotFound(AppException):
    status_code = 404
    code = "USER_NOT_FOUND"
    message = "User not found"

class EmailAlreadyExists(AppException):
    status_code = 409
    code = "EMAIL_ALREADY_EXISTS"
    message = "A user with this email already exists"
```

### 9.2 Global Exception Handler

```python
# src/core/exceptions.py
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    logger.warning("app_exception", code=exc.code, path=request.url.path)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )

async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled_exception", exc_info=True, path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"}},
    )
```

---

## 10. Testing Strategy

### 10.1 Test Pyramid

```
         ┌──────────┐
         │  E2E (5%)│  Playwright — critical user journeys
         ├──────────┤
         │Integ(25%)│  Real DB + real API — test service/router layers
         ├──────────┤
         │Unit (70%)│  Service/util logic — fast, isolated
         └──────────┘
```

### 10.2 Backend Test Setup

```python
# tests/conftest.py
@pytest.fixture(scope="session")
async def engine():
    engine = create_async_engine(settings.TEST_DATABASE_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest.fixture
async def db(engine):
    # Wrap each test in a transaction that rolls back
    async with engine.begin() as conn:
        async with AsyncSession(bind=conn) as session:
            yield session
            await session.rollback()  # Never persists to test DB

@pytest.fixture
async def client(db):
    app.dependency_overrides[get_db] = lambda: db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
```

### 10.3 Test Naming Convention

```python
# Pattern: test_{action}_{condition}_{expected_outcome}
async def test_register_with_existing_email_returns_409():
async def test_login_with_wrong_password_returns_401():
async def test_get_user_as_admin_returns_all_fields():
```

### 10.4 Frontend Test Setup

```typescript
// src/test/setup.ts
import { server } from "./mocks/server";
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

// Test utilities — always wrap in providers
export function renderWithProviders(ui: ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>{ui}</BrowserRouter>
    </QueryClientProvider>
  );
}
```

---

## 11. Infrastructure & Docker

### 11.1 Development

```yaml
# docker-compose.yml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: startitup
      POSTGRES_USER: dev
      POSTGRES_PASSWORD: dev
    ports: ["5433:5432"]
    volumes: [postgres_data:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "dev"]
      interval: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
    command: redis-server --appendonly yes
    volumes: [redis_data:/data]

  backend:
    build: ./backend
    command: uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
    volumes: [./backend:/app]
    ports: ["8000:8000"]
    env_file: ./backend/.env
    depends_on:
      db: { condition: service_healthy }
      redis: { condition: service_started }

  worker:
    build: ./backend
    command: celery -A src.worker.celery worker --loglevel=info
    volumes: [./backend:/app]
    env_file: ./backend/.env
    depends_on: [db, redis]

  frontend:
    build: ./frontend
    command: npm run dev -- --host
    volumes: [./frontend:/app, /app/node_modules]
    ports: ["5173:5173"]

volumes:
  postgres_data:
  redis_data:
```

### 11.2 Production Multi-Stage Dockerfile (Backend)

```dockerfile
# backend/Dockerfile
FROM python:3.12-slim AS base
WORKDIR /app
RUN pip install uv

FROM base AS deps
COPY pyproject.toml .
RUN uv pip install --system -r pyproject.toml

FROM base AS production
COPY --from=deps /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY src/ ./src/
RUN useradd --no-create-home appuser && chown -R appuser /app
USER appuser
EXPOSE 8000
CMD ["gunicorn", "src.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

### 11.3 Production Multi-Stage Dockerfile (Frontend)

```dockerfile
# frontend/Dockerfile
FROM node:20-alpine AS deps
WORKDIR /app
COPY package*.json .
RUN npm ci

FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM nginx:alpine AS production
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

---

## 12. Observability

### 12.1 Structured Logging

Every log line is JSON — machine-parseable, aggregatable.

```python
# src/core/logging.py
import structlog

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),  # JSON in production
    ],
    wrapper_class=structlog.BoundLogger,
)

# Usage
logger = structlog.get_logger()
logger.info("user_registered", user_id=str(user.id), email=user.email)
logger.error("payment_failed", user_id=str(user.id), error=str(exc))
```

### 12.2 Health Endpoints

```python
@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": settings.APP_VERSION}

@app.get("/health/ready")
async def readiness(db: AsyncSession = Depends(get_db), redis: Redis = Depends(get_redis)) -> dict:
    await db.execute(text("SELECT 1"))
    await redis.ping()
    return {"status": "ready"}
```

### 12.3 Request Tracing

```python
# Every request gets a unique X-Request-ID, logged with every log line
class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid4()))
        structlog.contextvars.bind_contextvars(request_id=request_id)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
```

---

## 13. CI/CD Pipeline

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  backend:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env: { POSTGRES_PASSWORD: test }
        options: --health-cmd pg_isready
      redis:
        image: redis:7
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install uv && uv pip install --system -r requirements.txt
      - run: ruff check .                     # Lint
      - run: ruff format --check .            # Format
      - run: mypy src/                        # Type check
      - run: pytest --cov=src --cov-report=xml
      - uses: codecov/codecov-action@v4       # Coverage report

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: "20", cache: "npm" }
      - run: npm ci
      - run: npm run typecheck
      - run: npm run lint
      - run: npm test -- --coverage --watchAll=false

  docker:
    needs: [backend, frontend]
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - run: docker build -t startitup-backend ./backend
      - run: docker build -t startitup-frontend ./frontend
```

---

## 14. Key Architecture Decisions

### ADR-001: Domain-Driven Backend Structure
**Decision**: Each feature (`auth`, `users`, etc.) owns its own `router`, `service`, `repository`, `schemas`, `exceptions`.
**Why**: Prevents god-files, makes features independently testable and replaceable. Scales to 20+ features without cognitive overhead.

### ADR-002: Three-Layer Backend (Router → Service → Repository)
**Decision**: Strict separation — routers handle HTTP only, services handle business logic, repositories handle DB.
**Why**: Business logic in services is testable without HTTP or DB. DB queries in repositories can be swapped (e.g., cache-first). Prevents the common mistake of fat routers with embedded SQL.

### ADR-003: Repository Pattern Over Active Record
**Decision**: Use repository classes over SQLAlchemy's Active Record pattern.
**Why**: Keeps models as pure data containers. Makes testing without DB straightforward. Enables future caching at the repository layer.

### ADR-004: UUID Primary Keys
**Decision**: All tables use `UUID` PKs, not serial `INTEGER`.
**Why**: Safe to expose in URLs (not enumerable). Can be generated client-side. Safe for future database sharding. No sequential ID leakage.

### ADR-005: Soft Deletes on User Data
**Decision**: User-owned data uses `deleted_at` timestamp, never `DELETE`.
**Why**: Regulatory compliance (audit trail). Accidental deletion recovery. Referential integrity maintained.

### ADR-006: Access Token in Memory, Refresh Token in httpOnly Cookie
**Decision**: Store access JWT in Zustand (JS memory), refresh token in httpOnly `SameSite=Strict` cookie.
**Why**: httpOnly prevents XSS reading the refresh token. Memory storage for access token is safer than localStorage. SameSite=Strict prevents CSRF. Stateless access token + stateful refresh token enables revocation.

### ADR-007: Cursor Pagination Over OFFSET
**Decision**: Use cursor-based pagination for all list endpoints with >1k expected rows.
**Why**: `OFFSET N` requires scanning N rows — O(N) performance. Cursors are O(1). Critical for user feeds, activity logs, any high-volume list.

### ADR-008: React Query for Server State, Zustand for UI State
**Decision**: Zero overlap — React Query owns everything from the API, Zustand owns UI-only state (sidebar, theme, toast queue).
**Why**: Copying API data into Zustand breaks background updates and cache invalidation. Separation of concerns is clean and explicit.

### ADR-009: Feature-Based Frontend Structure
**Decision**: `src/features/[name]/` owns its components, hooks, pages, and schemas. No cross-feature imports.
**Why**: Features can be deleted, renamed, or extracted into a separate app with zero ripple effects. Prevents the "shared hell" of component folders that become unmanageable.

### ADR-010: Celery for Async Jobs, Not FastAPI BackgroundTasks
**Decision**: Any task >500ms or that needs retry logic uses Celery. BackgroundTasks only for fire-and-forget <500ms.
**Why**: `BackgroundTasks` crash silently with no retry. Celery provides retry policies, dead-letter queues, monitoring (Flower), and horizontal scaling of workers independently from the web process.
