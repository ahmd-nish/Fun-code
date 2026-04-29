/**
 * Centralized React Query key factory.
 *
 * Convention: keys match the API route they correspond to.
 * Use array keys so React Query can perform partial cache invalidation.
 *
 * @example
 * // Invalidate all user queries
 * queryClient.invalidateQueries({ queryKey: queryKeys.users.all })
 *
 * // Invalidate a specific user
 * queryClient.invalidateQueries({ queryKey: queryKeys.users.detail(userId) })
 */
export const queryKeys = {
  auth: {
    me: ['auth', 'me'] as const,
  },
  users: {
    all: ['users'] as const,
    list: (params: Record<string, unknown>) => ['users', 'list', params] as const,
    detail: (id: string) => ['users', id] as const,
  },
  problems: {
    all: ['problems'] as const,
    detail: (slug: string) => ['problems', slug] as const,
  },
  sessions: {
    detail: (id: string) => ['sessions', id] as const,
    report: (id: string) => ['sessions', id, 'report'] as const,
  },
} as const
