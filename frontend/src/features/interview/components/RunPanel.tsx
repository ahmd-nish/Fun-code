import { useState } from 'react'
import { useRunCode } from '../hooks/useSession'
import type { RunResult } from '@/types'

interface RunPanelProps {
  sessionId: string
  code: string
  language: string
}

export function RunPanel({ sessionId, code, language }: RunPanelProps) {
  const [stdin, setStdin] = useState('')
  const [result, setResult] = useState<RunResult | null>(null)
  const { mutate: runCode, isPending } = useRunCode()

  const handleRun = () => {
    runCode(
      { sessionId, code, language, stdin },
      { onSuccess: (data) => setResult(data) },
    )
  }

  return (
    <div className="flex flex-col h-full bg-[#1e1e1e]">
      {/* Toolbar */}
      <div className="flex items-center gap-3 px-4 py-2 border-b border-gray-700">
        <span className="text-xs text-gray-400 font-medium uppercase tracking-wider">Output</span>
        <button
          onClick={handleRun}
          disabled={isPending}
          className="ml-auto flex items-center gap-1.5 px-4 py-1.5 rounded text-sm font-medium bg-green-600 hover:bg-green-500 text-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {isPending ? (
            <>
              <svg className="w-3.5 h-3.5 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              Running…
            </>
          ) : (
            <>
              <svg className="w-3.5 h-3.5" fill="currentColor" viewBox="0 0 24 24">
                <path d="M8 5v14l11-7z" />
              </svg>
              Run
            </>
          )}
        </button>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* stdin */}
        <div className="w-1/3 border-r border-gray-700 flex flex-col">
          <div className="px-3 py-1.5 text-xs text-gray-500 font-medium border-b border-gray-700">
            stdin
          </div>
          <textarea
            value={stdin}
            onChange={(e) => setStdin(e.target.value)}
            placeholder="Optional input…"
            className="flex-1 resize-none bg-transparent text-gray-300 text-sm font-mono p-3 focus:outline-none"
          />
        </div>

        {/* stdout / stderr */}
        <div className="flex-1 flex flex-col overflow-hidden">
          {result ? (
            <>
              <div className="px-3 py-1.5 text-xs text-gray-500 font-medium border-b border-gray-700 flex items-center gap-2">
                <span>stdout</span>
                <span
                  className={`ml-auto px-1.5 py-0.5 rounded text-xs font-mono ${
                    result.exit_code === 0 ? 'bg-green-800 text-green-200' : 'bg-red-900 text-red-200'
                  }`}
                >
                  exit {result.exit_code}
                </span>
                <span className="text-gray-600">{result.duration_ms}ms</span>
              </div>
              <div className="flex-1 overflow-y-auto p-3 font-mono text-sm whitespace-pre-wrap text-gray-200">
                {result.stdout || <span className="text-gray-600 italic">no output</span>}
              </div>
              {result.stderr && (
                <div className="border-t border-gray-700">
                  <div className="px-3 py-1.5 text-xs text-red-400 font-medium border-b border-gray-700">
                    stderr
                  </div>
                  <div className="p-3 font-mono text-sm whitespace-pre-wrap text-red-300 max-h-24 overflow-y-auto">
                    {result.stderr}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center text-sm text-gray-600 italic">
              Press Run to execute your code
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
