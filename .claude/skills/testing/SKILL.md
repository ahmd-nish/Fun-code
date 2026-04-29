---
name: testing
description: Testing specialist for FastAPI (pytest) and React (Jest + RTL). Use when writing tests, fixing failing tests, setting up test fixtures, or improving test coverage.
when_to_use: Triggered when writing pytest tests, React Testing Library tests, MSW mocks, test fixtures, or debugging test failures.
allowed-tools: Read Glob Grep Bash(pytest *) Bash(npm test) Bash(npm run test:coverage)
---

# Testing — pytest + Jest + React Testing Library

## Backend Testing (pytest)

### Setup Pattern
```python
# tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

@pytest.fixture(scope="session")
async def engine():
    engine = create_async_engine("postgresql+asyncpg://test:test@localhost:5433/test_db")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
async def db(engine):
    async with AsyncSession(engine) as session:
        yield session
        await session.rollback()

@pytest.fixture
async def client(app, db):
    app.dependency_overrides[get_db] = lambda: db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
```

### Test Structure
```python
# tests/test_users.py
class TestCreateUser:
    async def test_creates_user_successfully(self, client, db):
        response = await client.post("/api/v1/users", json={
            "email": "test@example.com",
            "password": "securepassword123",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "test@example.com"
        assert "hashed_password" not in data

    async def test_returns_409_for_duplicate_email(self, client, db):
        await create_user(db, email="existing@example.com")
        response = await client.post("/api/v1/users", json={
            "email": "existing@example.com",
            "password": "password123",
        })
        assert response.status_code == 409
```

### Coverage Rules
- Happy path + at least 2 edge cases per endpoint
- Test auth boundaries — unauthenticated, wrong role, own resource vs others
- No mocking the database — use a real test DB (prevents migration drift)

## Frontend Testing (Jest + RTL)

### Setup Pattern
```tsx
// src/test/setup.ts — runs before each test
import '@testing-library/jest-dom';
import { server } from './mocks/server';
beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

### MSW Handlers
```ts
// src/test/mocks/handlers.ts
import { http, HttpResponse } from 'msw';

export const handlers = [
  http.get('/api/v1/users/:id', ({ params }) => {
    return HttpResponse.json({
      id: params.id,
      email: 'test@example.com',
    });
  }),
];
```

### Component Test Pattern
```tsx
// What to test: behavior visible to users, not implementation
test('shows user email after loading', async () => {
  render(<UserCard userId="123" />);

  // Don't test loading state unless it matters to UX
  expect(await screen.findByText('test@example.com')).toBeInTheDocument();
});

test('calls onEdit when edit button is clicked', async () => {
  const onEdit = jest.fn();
  render(<UserCard userId="123" onEdit={onEdit} />);
  await userEvent.click(await screen.findByRole('button', { name: /edit/i }));
  expect(onEdit).toHaveBeenCalledOnce();
});
```

### Rules
- Query by role/label/text — never by test-id unless absolutely necessary
- Test user-visible behavior, not implementation details
- One test file per component, co-located: `UserCard.test.tsx` next to `UserCard.tsx`
- Aim for 80%+ coverage on business logic, 60%+ on UI components
