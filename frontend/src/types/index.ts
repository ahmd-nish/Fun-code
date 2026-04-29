/** Standard error shape returned by the API. */
export interface ApiError {
  detail: string
  code: string
}

/** Paginated response from the API. */
export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

/** Cursor-based paginated response. */
export interface CursorPage<T> {
  items: T[]
  next_cursor: string | null
  has_more: boolean
}

export interface User {
  id: string
  email: string
  isActive: boolean
  isSuperuser: boolean
  createdAt: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
}

export interface LoginResponse {
  user: User
  access_token: string
  token_type: string
}

// ── Interview domain types ────────────────────────────────────────────────────

export type Difficulty = 'easy' | 'medium' | 'hard'
export type SessionStatus = 'pending' | 'active' | 'completed' | 'abandoned'
export type ReportStatus = 'pending' | 'generating' | 'ready' | 'error'

export interface ProblemSummary {
  id: string
  slug: string
  title: string
  difficulty: Difficulty
}

export interface ProblemDetail extends ProblemSummary {
  description: string
  examples: Array<{ input: string; output: string; explanation?: string }>
  constraints: string[]
  starter_code: Record<string, string>
}

export interface SessionResponse {
  id: string
  problem_id: string
  user_id: string
  status: SessionStatus
  language: string
  final_code: string | null
  started_at: string
  ended_at: string | null
}

export interface RunResult {
  id: string
  session_id: string
  language: string
  stdout: string
  stderr: string
  exit_code: number
  duration_ms: number
}

export interface FeedbackItem {
  timestamp_offset_seconds: number
  observation: string
  suggestion: string
}

export interface EvaluationResult {
  overall_score: number
  correctness_score: number
  approach_score: number
  time_management_score: number
  specific_feedback: FeedbackItem[]
  strengths: string[]
  improvements: string[]
  verdict: string
}

export interface ReportResponse {
  id: string
  session_id: string
  status: ReportStatus
  content: EvaluationResult | null
  generated_at: string | null
  problem: ProblemSummary | null
  session: SessionResponse | null
}
