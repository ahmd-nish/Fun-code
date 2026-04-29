---
name: backend
description: FastAPI + PostgreSQL + SQLAlchemy specialist. Use when writing API routes, database models, Pydantic schemas, Alembic migrations, authentication, or background tasks.
when_to_use: Triggered when writing FastAPI endpoints, SQLAlchemy models, Alembic migrations, Pydantic schemas, JWT auth, or database queries.
allowed-tools: Read Glob Grep Bash(pytest) Bash(alembic *)
---

# Backend — FastAPI + PostgreSQL + SQLAlchemy 2.0

## Project Structure
```
backend/
├── app/
│   ├── main.py            # FastAPI app init, middleware, routers
│   ├── config.py          # Settings via pydantic-settings
│   ├── database.py        # Async engine + session factory
│   ├── models/            # SQLAlchemy ORM models
│   ├── schemas/           # Pydantic request/response schemas
│   ├── routers/           # APIRouter per feature
│   ├── services/          # Business logic (no DB calls in routers)
│   ├── dependencies/      # FastAPI Depends() functions
│   └── utils/             # Shared utilities
├── tests/
│   ├── conftest.py        # pytest fixtures (test DB, client)
│   └── test_*.py
├── alembic/
└── .env
```

## Route Pattern
- All routes `async def`
- Business logic in `services/`, not in routers
- Always use typed response models

```python
# routers/users.py
router = APIRouter(prefix="/api/v1/users", tags=["users"])

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    return await user_service.get_by_id(db, user_id)
```

## SQLAlchemy 2.0 Models
```python
# models/user.py
class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    is_active: Mapped[bool] = mapped_column(default=True)
```

## Pydantic Schemas
- Separate schemas: `CreateRequest`, `UpdateRequest`, `Response`
- Response schemas always inherit from `BaseModel` — never expose hashed_password

```python
# schemas/user.py
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

class UserResponse(BaseModel):
    id: UUID
    email: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
```

## Error Handling
- Use `HTTPException` with consistent detail format
- Custom exception handlers in `main.py`

```python
raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail={"message": "User not found", "code": "USER_NOT_FOUND"},
)
```

## Database Sessions
```python
# dependencies/db.py
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

## Migrations
- Generate: `alembic revision --autogenerate -m "add users table"`
- Apply: `alembic upgrade head`
- Always review generated migration before applying
- Never edit an already-applied migration — create a new one

## After Every Change
1. Run `pytest` — all tests must pass
2. Check `alembic upgrade head` still works cleanly
3. Verify OpenAPI docs at `/docs` reflect the changes
