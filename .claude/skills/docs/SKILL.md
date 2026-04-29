---
name: docs
description: Documentation specialist. Use when writing docstrings, README sections, OpenAPI descriptions, changelogs, Architecture Decision Records (ADRs), or API usage guides.
when_to_use: Triggered when documenting functions, adding OpenAPI metadata to routes, updating README, writing ADRs, or generating a changelog entry.
disable-model-invocation: false
---

# Documentation Standards

## Python Docstrings (Google Style)
```python
async def create_user(db: AsyncSession, data: UserCreate) -> User:
    """Create a new user account.

    Args:
        db: Async database session.
        data: Validated user creation data including email and password.

    Returns:
        The newly created User instance with a generated UUID.

    Raises:
        HTTPException: 409 if a user with the same email already exists.

    Example:
        >>> user = await create_user(db, UserCreate(email="a@b.com", password="pass"))
    """
```

## FastAPI OpenAPI Metadata
Every route must have:
```python
@router.post(
    "/users",
    response_model=UserResponse,
    status_code=201,
    summary="Create a new user",
    description="Registers a new user account. Returns the created user without sensitive fields.",
    responses={
        409: {"description": "Email already registered"},
        422: {"description": "Validation error"},
    },
    tags=["users"],
)
```

## TypeScript JSDoc
```ts
/**
 * Fetches a user by ID from the API.
 * @param id - The UUID of the user to fetch.
 * @returns The user data or undefined if not found.
 * @throws {ApiError} When the request fails with a non-404 status.
 */
export async function getUser(id: string): Promise<User | undefined> {
```

## README Structure
```markdown
# Project Name
One-line description.

## Quick Start
Minimum steps to run locally (< 5 commands).

## Development
Full local setup, env vars, database setup.

## Architecture
Key decisions, folder structure, data flow.

## API
Link to /docs (Swagger) or key endpoint list.

## Testing
How to run tests, coverage report command.

## Deployment
How to deploy, environment requirements.
```

## Architecture Decision Record (ADR)
Create `docs/adr/NNN-title.md` for every significant technical decision:
```markdown
# ADR-001: Use PostgreSQL with async SQLAlchemy

**Status**: Accepted
**Date**: YYYY-MM-DD

## Context
Why did this decision need to be made?

## Decision
What was decided?

## Consequences
What are the trade-offs? What becomes easier/harder?
```

## Changelog (Keep a Changelog Format)
```markdown
## [Unreleased]
### Added
- Feature X for users to do Y

### Fixed
- Bug where Z happened under condition W

### Changed
- Behaviour of A now does B instead of C
```
Always update CHANGELOG.md before merging a PR.
