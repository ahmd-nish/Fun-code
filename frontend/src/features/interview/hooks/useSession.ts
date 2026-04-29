import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys'
import api from '@/lib/axios'
import type { SessionResponse, ProblemDetail, RunResult, ReportResponse } from '@/types'

// ── API calls ─────────────────────────────────────────────────────────────────

export async function createSession(problemId: string, language: string): Promise<SessionResponse> {
  const { data } = await api.post<SessionResponse>('/api/v1/sessions', { problem_id: problemId, language })
  return data
}

export async function endSession(sessionId: string, finalCode: string): Promise<SessionResponse> {
  const { data } = await api.post<SessionResponse>(`/api/v1/sessions/${sessionId}/end`, {
    final_code: finalCode,
  })
  return data
}

export async function runCode(
  sessionId: string,
  code: string,
  language: string,
  stdin?: string,
): Promise<RunResult> {
  const { data } = await api.post<RunResult>(`/api/v1/sessions/${sessionId}/run`, {
    code,
    language,
    stdin: stdin ?? '',
  })
  return data
}

export async function fetchReport(sessionId: string): Promise<ReportResponse> {
  const { data } = await api.get<ReportResponse>(`/api/v1/sessions/${sessionId}/report`)
  return data
}

export async function fetchProblemBySlug(slug: string): Promise<ProblemDetail> {
  const { data } = await api.get<ProblemDetail>(`/api/v1/problems/${slug}`)
  return data
}

export async function fetchProblems(): Promise<ProblemDetail[]> {
  const { data } = await api.get<ProblemDetail[]>('/api/v1/problems')
  return data
}

// ── Hooks ─────────────────────────────────────────────────────────────────────

export function useProblem(slug: string) {
  return useQuery({
    queryKey: queryKeys.problems.detail(slug),
    queryFn: () => fetchProblemBySlug(slug),
    enabled: !!slug,
    staleTime: 10 * 60 * 1000,
  })
}

export function useProblems() {
  return useQuery({
    queryKey: queryKeys.problems.all,
    queryFn: fetchProblems,
    staleTime: 5 * 60 * 1000,
  })
}

export function useReport(sessionId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.sessions.report(sessionId),
    queryFn: () => fetchReport(sessionId),
    enabled: !!sessionId && enabled,
    // Poll while the report is still generating
    refetchInterval: (query) => {
      const status = query.state.data?.status
      if (status === 'pending' || status === 'generating') return 3000
      return false
    },
  })
}

export function useCreateSession() {
  return useMutation({
    mutationFn: ({ problemId, language }: { problemId: string; language: string }) =>
      createSession(problemId, language),
  })
}

export function useEndSession() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ sessionId, finalCode }: { sessionId: string; finalCode: string }) =>
      endSession(sessionId, finalCode),
    onSuccess: (_, { sessionId }) => {
      qc.invalidateQueries({ queryKey: queryKeys.sessions.report(sessionId) })
    },
  })
}

export function useRunCode() {
  return useMutation({
    mutationFn: ({
      sessionId,
      code,
      language,
      stdin,
    }: {
      sessionId: string
      code: string
      language: string
      stdin?: string
    }) => runCode(sessionId, code, language, stdin),
  })
}
