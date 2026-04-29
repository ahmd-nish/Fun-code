import { useParams, useNavigate } from 'react-router-dom'
import { useReport } from '../hooks/useSession'
import type { EvaluationResult, FeedbackItem } from '@/types'

function ScoreBar({ label, score }: { label: string; score: number }) {
  const pct = (score / 10) * 100
  const color =
    score >= 8 ? 'bg-green-500' : score >= 5 ? 'bg-yellow-500' : 'bg-red-500'
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-sm">
        <span className="text-gray-300">{label}</span>
        <span className="font-semibold text-white">{score}/10</span>
      </div>
      <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

function FeedbackCard({ item, index }: { item: FeedbackItem; index: number }) {
  const mins = Math.floor(item.timestamp_offset_seconds / 60)
  const secs = Math.round(item.timestamp_offset_seconds % 60)
  const ts = `${mins}:${secs.toString().padStart(2, '0')}`

  return (
    <div className="rounded-lg border border-gray-700 bg-gray-800 p-4 space-y-2">
      <div className="flex items-center gap-2">
        <span className="text-xs font-mono text-gray-500 bg-gray-700 px-2 py-0.5 rounded">
          {ts}
        </span>
        <span className="text-xs text-gray-500">#{index + 1}</span>
      </div>
      <p className="text-sm text-gray-200">{item.observation}</p>
      <p className="text-sm text-brand-400 flex gap-2">
        <span className="text-gray-500 shrink-0">→</span>
        {item.suggestion}
      </p>
    </div>
  )
}

function ReportContent({ report }: { report: EvaluationResult }) {
  return (
    <div className="space-y-10">
      {/* Verdict */}
      <div className="rounded-xl border border-gray-700 bg-gray-800 p-6">
        <p className="text-lg font-medium text-white leading-relaxed">{report.verdict}</p>
      </div>

      {/* Scores */}
      <section>
        <h2 className="text-xs font-semibold uppercase tracking-widest text-gray-500 mb-4">
          Scores
        </h2>
        <div className="space-y-4">
          <ScoreBar label="Overall" score={report.overall_score} />
          <ScoreBar label="Correctness" score={report.correctness_score} />
          <ScoreBar label="Approach" score={report.approach_score} />
          <ScoreBar label="Time Management" score={report.time_management_score} />
        </div>
      </section>

      {/* Strengths + Improvements */}
      <div className="grid grid-cols-2 gap-6">
        <section>
          <h2 className="text-xs font-semibold uppercase tracking-widest text-green-400 mb-3">
            Strengths
          </h2>
          <ul className="space-y-2">
            {report.strengths.map((s, i) => (
              <li key={i} className="flex gap-2 text-sm text-gray-300">
                <span className="text-green-400 shrink-0">✓</span>
                {s}
              </li>
            ))}
          </ul>
        </section>
        <section>
          <h2 className="text-xs font-semibold uppercase tracking-widest text-red-400 mb-3">
            To Improve
          </h2>
          <ul className="space-y-2">
            {report.improvements.map((s, i) => (
              <li key={i} className="flex gap-2 text-sm text-gray-300">
                <span className="text-red-400 shrink-0">✗</span>
                {s}
              </li>
            ))}
          </ul>
        </section>
      </div>

      {/* Specific feedback timeline */}
      {report.specific_feedback.length > 0 && (
        <section>
          <h2 className="text-xs font-semibold uppercase tracking-widest text-gray-500 mb-4">
            Timestamped Feedback
          </h2>
          <div className="space-y-3">
            {report.specific_feedback.map((item, i) => (
              <FeedbackCard key={i} item={item} index={i} />
            ))}
          </div>
        </section>
      )}
    </div>
  )
}

export default function ReportPage() {
  const { sessionId = '' } = useParams<{ sessionId: string }>()
  const navigate = useNavigate()
  const { data: report, isLoading } = useReport(sessionId, !!sessionId)

  const isPending = !report || report.status === 'pending' || report.status === 'generating'

  return (
    <div className="min-h-screen bg-[#111] text-white">
      <div className="max-w-3xl mx-auto px-6 py-12">
        {/* Header */}
        <div className="flex items-center justify-between mb-10">
          <div>
            <h1 className="text-2xl font-bold">Interview Report</h1>
            <p className="text-sm text-gray-500 mt-1 font-mono">{sessionId}</p>
          </div>
          <button
            onClick={() => navigate('/dashboard')}
            className="text-sm text-gray-400 hover:text-white transition-colors"
          >
            ← Dashboard
          </button>
        </div>

        {isLoading || isPending ? (
          <div className="flex flex-col items-center justify-center py-32 gap-4">
            <div className="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
            <p className="text-gray-400 text-sm">
              {report?.status === 'generating'
                ? 'Generating your feedback report…'
                : 'Waiting for evaluation to start…'}
            </p>
          </div>
        ) : report?.status === 'error' ? (
          <div className="rounded-lg border border-red-800 bg-red-900/20 p-6 text-red-300 text-sm">
            Evaluation failed. Please contact support or try again.
          </div>
        ) : report?.content ? (
          <ReportContent report={report.content} />
        ) : null}
      </div>
    </div>
  )
}
