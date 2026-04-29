import { useState, useEffect, useRef, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ProblemPanel } from '../components/ProblemPanel'
import { CodeEditor } from '../components/CodeEditor'
import { RunPanel } from '../components/RunPanel'
import { useProblem, useCreateSession, useEndSession } from '../hooks/useSession'

const LANGUAGES = ['python', 'javascript', 'typescript', 'java', 'cpp', 'go'] as const
type Language = (typeof LANGUAGES)[number]

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}:${s.toString().padStart(2, '0')}`
}

export default function InterviewPage() {
  const { problemSlug = '' } = useParams<{ problemSlug: string }>()
  const navigate = useNavigate()

  const [language, setLanguage] = useState<Language>('python')
  const [code, setCode] = useState('')
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [elapsed, setElapsed] = useState(0)
  const [isEnding, setIsEnding] = useState(false)
  const sessionCreated = useRef(false)

  const { data: problem, isLoading: problemLoading, error: problemError } = useProblem(problemSlug)
  const { mutate: createSession } = useCreateSession()
  const { mutate: endSession } = useEndSession()

  // Seed initial code from starter_code when problem loads
  useEffect(() => {
    if (problem?.starter_code?.[language]) {
      setCode(problem.starter_code[language])
    }
  }, [problem, language])

  // Create session once — after problem is loaded
  useEffect(() => {
    if (!problem || sessionCreated.current) return
    sessionCreated.current = true
    createSession(
      { problemId: problem.id, language },
      { onSuccess: (session) => setSessionId(session.id) },
    )
  }, [problem, language, createSession])

  // Session timer
  useEffect(() => {
    if (!sessionId) return
    const t = setInterval(() => setElapsed((s) => s + 1), 1000)
    return () => clearInterval(t)
  }, [sessionId])

  const handleEnd = useCallback(() => {
    if (!sessionId || isEnding) return
    setIsEnding(true)
    endSession(
      { sessionId, finalCode: code },
      {
        onSuccess: () => navigate(`/report/${sessionId}`),
        onError: () => setIsEnding(false),
      },
    )
  }, [sessionId, code, isEnding, endSession, navigate])

  if (problemLoading) {
    return (
      <div className="flex h-screen items-center justify-center bg-[#1a1a1a]">
        <div className="text-gray-400">Loading problem…</div>
      </div>
    )
  }

  if (problemError || !problem) {
    return (
      <div className="flex h-screen items-center justify-center bg-[#1a1a1a]">
        <div className="text-red-400">Problem not found.</div>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-screen bg-[#1a1a1a] text-white overflow-hidden">
      {/* ── Top bar ─────────────────────────────────────────────────────────── */}
      <header className="flex items-center gap-4 px-4 h-12 bg-[#252526] border-b border-gray-700 shrink-0">
        <span className="text-sm font-semibold text-white">Startitup</span>

        <div className="w-px h-5 bg-gray-700" />

        {/* Language picker */}
        <select
          value={language}
          onChange={(e) => setLanguage(e.target.value as Language)}
          disabled={!!sessionId}
          className="text-sm bg-[#3c3c3c] text-gray-200 border border-gray-600 rounded px-2 py-1 focus:outline-none focus:ring-1 focus:ring-brand-500 disabled:opacity-50"
        >
          {LANGUAGES.map((l) => (
            <option key={l} value={l}>
              {l}
            </option>
          ))}
        </select>

        {/* Timer */}
        <div className="ml-auto flex items-center gap-1.5 text-sm tabular-nums">
          <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10" />
            <path d="M12 6v6l4 2" strokeLinecap="round" />
          </svg>
          <span className={elapsed > 25 * 60 ? 'text-red-400 font-semibold' : 'text-gray-300'}>
            {formatTime(elapsed)}
          </span>
        </div>

        {/* WS status dot */}
        <div
          className={`w-2 h-2 rounded-full ${sessionId ? 'bg-green-400' : 'bg-yellow-400 animate-pulse'}`}
          title={sessionId ? 'Session active' : 'Starting session…'}
        />

        {/* End interview */}
        <button
          onClick={handleEnd}
          disabled={!sessionId || isEnding}
          className="px-3 py-1 rounded text-sm font-medium bg-red-700 hover:bg-red-600 text-white disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
        >
          {isEnding ? 'Ending…' : 'End Interview'}
        </button>
      </header>

      {/* ── Main split ──────────────────────────────────────────────────────── */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left: Problem */}
        <div className="w-[38%] min-w-[300px] border-r border-gray-700 overflow-hidden">
          <ProblemPanel problem={problem} />
        </div>

        {/* Right: Editor + Run panel */}
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Editor — takes 65% */}
          <div className="flex-[65] min-h-0 border-b border-gray-700">
            <CodeEditor
              sessionId={sessionId}
              language={language}
              value={code}
              onChange={setCode}
              readOnly={isEnding}
            />
          </div>

          {/* Run panel — takes 35% */}
          <div className="flex-[35] min-h-0">
            {sessionId ? (
              <RunPanel sessionId={sessionId} code={code} language={language} />
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-gray-600 italic bg-[#1e1e1e]">
                Connecting…
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
