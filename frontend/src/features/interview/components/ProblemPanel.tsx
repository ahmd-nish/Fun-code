import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { ProblemDetail } from '@/types'

interface ProblemPanelProps {
  problem: ProblemDetail
}

const DIFFICULTY_COLORS: Record<string, string> = {
  easy: 'text-green-400 bg-green-400/10',
  medium: 'text-yellow-400 bg-yellow-400/10',
  hard: 'text-red-400 bg-red-400/10',
}

// Backend returns constraints as a newline-separated string or null
function parseConstraints(raw: unknown): string[] {
  if (!raw) return []
  if (Array.isArray(raw)) return raw.map(String)
  return String(raw).split('\n').filter(Boolean)
}

export function ProblemPanel({ problem }: ProblemPanelProps) {
  const constraints = parseConstraints(problem.constraints)
  const examples = problem.examples ?? []

  return (
    <div className="flex flex-col h-full overflow-y-auto bg-[#1e1e1e] text-gray-200">
      <div className="p-5 border-b border-gray-700">
        <div className="flex items-center gap-3">
          <h1 className="text-xl font-semibold text-white">{problem.title}</h1>
          <span
            className={`text-xs font-medium px-2 py-0.5 rounded capitalize ${DIFFICULTY_COLORS[problem.difficulty] ?? ''}`}
          >
            {problem.difficulty}
          </span>
        </div>
      </div>

      <div className="p-5 flex-1 overflow-y-auto">
        <div className="prose prose-invert prose-sm max-w-none">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{problem.description}</ReactMarkdown>
        </div>

        {examples.length > 0 && (
          <div className="mt-6 space-y-4">
            <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">Examples</h3>
            {examples.map((ex, i) => (
              <div key={i} className="rounded-lg bg-gray-800 p-4 text-sm space-y-2">
                <div>
                  <span className="text-gray-400 font-medium">Input: </span>
                  <code className="text-green-300">{ex.input}</code>
                </div>
                <div>
                  <span className="text-gray-400 font-medium">Output: </span>
                  <code className="text-blue-300">{ex.output}</code>
                </div>
                {ex.explanation && (
                  <div>
                    <span className="text-gray-400 font-medium">Explanation: </span>
                    <span className="text-gray-300">{ex.explanation}</span>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {constraints.length > 0 && (
          <div className="mt-6">
            <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider mb-2">
              Constraints
            </h3>
            <ul className="space-y-1">
              {constraints.map((c, i) => (
                <li key={i} className="text-sm text-gray-300 flex gap-2">
                  <span className="text-gray-500 select-none">•</span>
                  <code className="text-yellow-200">{c}</code>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  )
}
