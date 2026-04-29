---
name: uiux
description: UI/UX design system and planning specialist. Use when designing new features, planning component structure, defining design tokens, reviewing layout and accessibility, or mapping user flows.
when_to_use: Triggered when planning a new page or feature UI, defining component hierarchy, reviewing visual design, accessibility audit, or user flow mapping.
---

# UI/UX — Design System + Planning

## Design Tokens (Tailwind)
```js
// tailwind.config.ts — project design tokens
colors: {
  brand: { 50: '#f0f9ff', 500: '#0ea5e9', 900: '#0c4a6e' },
  neutral: { 50: '#f8fafc', 500: '#64748b', 900: '#0f172a' },
  success: '#22c55e', warning: '#f59e0b', error: '#ef4444',
}
typography: {
  // Scale: xs(12) sm(14) base(16) lg(18) xl(20) 2xl(24) 3xl(30)
}
spacing: {
  // 4px base unit — use multiples: 4, 8, 12, 16, 24, 32, 48, 64
}
```

## Component Hierarchy Planning
Before building any feature, define:
1. **Page layout** — what regions exist (sidebar, header, main, panels)
2. **Containers** — data-fetching components (one per API call)
3. **Presentational** — pure display components (no API calls)
4. **Atoms** — buttons, inputs, badges, avatars (from component library)

## User Flow Template
For every new feature, document:
```
Entry point → [trigger/navigation]
Happy path  → Step 1 → Step 2 → Step 3 → Success state
Error paths → What can fail? → How does user recover?
Empty state → What shows when there's no data?
Loading     → What shows while data loads?
```

## Accessibility Rules (WCAG 2.1 AA)
- All interactive elements reachable by keyboard (Tab, Enter, Space, Arrow keys)
- Color contrast ratio ≥ 4.5:1 for body text, ≥ 3:1 for large text
- All images have meaningful `alt` text (or `alt=""` if decorative)
- Forms: every input has a visible `<label>` — no placeholder-only labels
- Focus indicators visible — never `outline: none` without replacement
- Error messages associated to their input via `aria-describedby`
- Page has a single `<h1>`, logical heading hierarchy

## Responsive Breakpoints
```
Mobile:  < 640px   (default, mobile-first)
Tablet:  640px+    sm:
Desktop: 1024px+   lg:
Wide:    1280px+   xl:
```
Always design mobile-first. Test at 375px (iPhone SE) and 1440px (desktop).

## Common UI Patterns

### Loading States
- Skeleton screens for content that has a defined shape
- Spinner only for actions (button submit, page transitions)
- Never block the entire page for partial data loads

### Empty States
- Always show a meaningful message + action
- "No results found" + "Create your first X" button

### Error States
- Inline validation errors on form blur
- Toast notifications for async action results
- Full error boundary for catastrophic failures

### Forms
- Show inline errors below the field, in red, with an icon
- Disable submit button while submitting
- Return focus to first error field after failed submission
- Success: clear form + show confirmation, or navigate away
