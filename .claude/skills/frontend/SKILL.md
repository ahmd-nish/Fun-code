---
name: frontend
description: React 18 + TypeScript + Tailwind specialist. Use when building components, hooks, pages, forms, routing, state management, or React Query data fetching.
when_to_use: Triggered when writing React components, TypeScript interfaces, Tailwind styles, Zustand stores, React Query hooks, or Vite config.
allowed-tools: Read Glob Grep Bash(npm run lint) Bash(npm run typecheck) Bash(npm test)
---

# Frontend — React 18 + TypeScript + Tailwind

## Project Structure
```
src/
├── features/          # Feature-based modules (auth, dashboard, etc.)
│   └── auth/
│       ├── components/    # Feature-specific components
│       ├── hooks/         # Feature-specific hooks
│       ├── pages/         # Route-level page components
│       └── index.ts       # Public API of this feature
├── components/        # Shared/global reusable components
├── hooks/             # Shared custom hooks
├── lib/
│   ├── api.ts         # Axios instance with interceptors
│   ├── queryKeys.ts   # React Query key constants
│   └── utils.ts       # Shared utilities
├── stores/            # Zustand global stores
├── types/             # Global TypeScript types
└── App.tsx
```

## Component Rules
- Functional components only — no class components
- Always export named, not default (except pages)
- Props interface named `[ComponentName]Props`
- Extract logic into custom hooks — keep components thin

```tsx
// Good pattern
interface UserCardProps {
  userId: string;
  onEdit?: () => void;
}

export function UserCard({ userId, onEdit }: UserCardProps) {
  const { data: user, isLoading } = useUser(userId);
  if (isLoading) return <Skeleton />;
  return <div className="...">{user?.name}</div>;
}
```

## Data Fetching — React Query
- All API calls go through React Query hooks in `src/features/*/hooks/`
- Use query key constants from `src/lib/queryKeys.ts`
- Invalidate after mutations — never mutate the cache directly

```tsx
// src/lib/queryKeys.ts
export const queryKeys = {
  users: {
    all: ['users'] as const,
    detail: (id: string) => ['users', id] as const,
  },
};

// Custom hook
export function useUser(id: string) {
  return useQuery({
    queryKey: queryKeys.users.detail(id),
    queryFn: () => api.get<User>(`/users/${id}`).then(r => r.data),
  });
}
```

## Global State — Zustand
- Only for truly global UI state (auth session, theme, notifications)
- Server state lives in React Query, not Zustand

```ts
// src/stores/authStore.ts
interface AuthState {
  user: User | null;
  setUser: (user: User | null) => void;
}
export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  setUser: (user) => set({ user }),
}));
```

## Tailwind Conventions
- Use Tailwind utility classes only — no inline styles, no CSS modules
- Group classes: layout → spacing → typography → colors → interactive
- Extract repeated class combos into a component, not @apply
- Dark mode via `dark:` prefix — always provide both variants

## Forms
- Use `react-hook-form` + `zod` for all forms
- Schema validation at the form level, not individual field level

```tsx
const schema = z.object({
  email: z.string().email(),
  password: z.string().min(8),
});

function LoginForm() {
  const { register, handleSubmit, formState: { errors } } = useForm({
    resolver: zodResolver(schema),
  });
}
```

## After Every Change
1. Run `npm run typecheck` — fix all TypeScript errors
2. Run `npm run lint` — fix all ESLint warnings
3. Verify the component renders correctly in the browser
