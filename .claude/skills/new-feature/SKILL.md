---
name: new-feature
description: Full-stack feature development orchestrator. Runs the complete workflow from planning to implementation to tests to docs.
disable-model-invocation: true
argument-hint: [feature description]
---

# New Feature Workflow: $ARGUMENTS

Follow these steps in order. Use the relevant skill at each phase.

## Phase 1 — Plan (use planner agent)
Use the `planner` subagent to:
- Break down the feature into backend tasks, frontend tasks, and tests
- Identify all API endpoints needed (method, path, request/response shape)
- Identify all DB model changes needed
- Define the component hierarchy for the UI
- Flag any risks or dependencies

Output a short task list before proceeding.

## Phase 2 — Backend (/backend skill)
1. Create or update SQLAlchemy models in `backend/app/models/`
2. Create Alembic migration: `alembic revision --autogenerate -m "$ARGUMENTS"`
3. Create Pydantic schemas (Create, Update, Response) in `backend/app/schemas/`
4. Implement service logic in `backend/app/services/`
5. Create router with typed endpoints in `backend/app/routers/`
6. Register router in `backend/app/main.py`
7. Run `pytest` — all tests must pass

## Phase 3 — Frontend (/frontend skill)
1. Add React Query hook in `src/features/[feature]/hooks/`
2. Add query key constants to `src/lib/queryKeys.ts`
3. Build container component (data fetching)
4. Build presentational components
5. Add route in `src/App.tsx` or router config
6. Run `npm run typecheck && npm run lint`

## Phase 4 — Tests (/testing skill)
1. Write pytest tests for each new endpoint (happy path + error cases)
2. Write RTL tests for new React components (user interactions)
3. Run full test suite — `pytest && npm test`
4. Coverage must not drop below baseline

## Phase 5 — UI Review (use ui-reviewer agent)
Ask the `ui-reviewer` to check the new UI components for:
- Visual consistency with the design system
- Proper loading/error/empty states
- Responsive layout at mobile and desktop

## Phase 6 — UX Review (use ux-enhancer agent)
Ask the `ux-enhancer` to review:
- User flow completeness (all paths covered)
- Accessibility (keyboard nav, ARIA, contrast)
- Interaction feedback (loading, success, error states)

## Phase 7 — Docs (/docs skill)
1. Add docstrings to all new Python functions
2. Add OpenAPI metadata (summary, description, responses) to all new routes
3. Add JSDoc to public TypeScript functions
4. Update CHANGELOG.md with the new feature

## Phase 8 — Commit
```bash
git add -A
git commit -m "feat: $ARGUMENTS"
git push
```
