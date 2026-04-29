import { useEffect, useRef, useCallback } from 'react'
import { useAuthStore } from '@/store/authStore'

export interface EditorEvent {
  type: 'RAW_CHANGE' | 'PASTE_LARGE' | 'MASS_DELETE' | 'IDLE_START' | 'IDLE_END'
  ts: string
  payload?: Record<string, unknown>
}

const WS_BASE = import.meta.env.VITE_WS_URL || 'ws://localhost:8000'
const FLUSH_INTERVAL_MS = 2000
const FLUSH_BATCH_SIZE = 50
const IDLE_THRESHOLD_MS = 30_000

export function useEditorWebSocket(sessionId: string | null) {
  const wsRef = useRef<WebSocket | null>(null)
  const bufferRef = useRef<EditorEvent[]>([])
  const flushTimerRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const idleTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const isIdleRef = useRef(false)
  const { idToken } = useAuthStore()

  const flush = useCallback(() => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return
    if (bufferRef.current.length === 0) return
    wsRef.current.send(JSON.stringify({ events: bufferRef.current }))
    bufferRef.current = []
  }, [])

  const enqueue = useCallback(
    (event: EditorEvent) => {
      bufferRef.current.push(event)
      if (bufferRef.current.length >= FLUSH_BATCH_SIZE) {
        flush()
      }
    },
    [flush],
  )

  const resetIdleTimer = useCallback(() => {
    if (idleTimerRef.current) clearTimeout(idleTimerRef.current)

    // If we were idle, emit IDLE_END
    if (isIdleRef.current) {
      isIdleRef.current = false
      enqueue({ type: 'IDLE_END', ts: new Date().toISOString() })
    }

    idleTimerRef.current = setTimeout(() => {
      isIdleRef.current = true
      enqueue({ type: 'IDLE_START', ts: new Date().toISOString() })
    }, IDLE_THRESHOLD_MS)
  }, [enqueue])

  // Connect WebSocket
  useEffect(() => {
    if (!sessionId || !idToken) return

    const ws = new WebSocket(`${WS_BASE}/ws/session/${sessionId}?token=${idToken}`)
    wsRef.current = ws

    ws.onopen = () => {
      flushTimerRef.current = setInterval(flush, FLUSH_INTERVAL_MS)
    }

    ws.onerror = (e) => console.error('[WS] error', e)

    ws.onclose = () => {
      if (flushTimerRef.current) clearInterval(flushTimerRef.current)
    }

    return () => {
      flush() // final flush on unmount
      ws.close()
      if (flushTimerRef.current) clearInterval(flushTimerRef.current)
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current)
    }
  }, [sessionId, idToken, flush])

  /**
   * Call on every Monaco onChange event.
   * Detects PASTE_LARGE, MASS_DELETE, and resets idle timer.
   */
  const onEditorChange = useCallback(
    (value: string | undefined, changes: Array<{ rangeLength: number; text: string }>) => {
      if (!value && value !== '') return

      resetIdleTimer()

      for (const change of changes) {
        const insertedLen = change.text.length
        const deletedLen = change.rangeLength

        // PASTE_LARGE: inserted text > 50 chars
        if (insertedLen > 50) {
          enqueue({
            type: 'PASTE_LARGE',
            ts: new Date().toISOString(),
            payload: { chars: insertedLen },
          })
        }

        // MASS_DELETE: deleted range spans >3 newlines
        const deletedLines = (change.text === '' ? 1 : 0) && deletedLen > 0
          ? 0
          : change.text === ''
            ? 0
            : 0

        // Simpler heuristic: rangeLength > 100 chars deleted with no inserted text
        if (change.text === '' && deletedLen > 100) {
          enqueue({
            type: 'MASS_DELETE',
            ts: new Date().toISOString(),
            payload: { chars: deletedLen },
          })
        }

        // Always log the raw change
        enqueue({
          type: 'RAW_CHANGE',
          ts: new Date().toISOString(),
          payload: { changes: [{ text: change.text, rangeLength: change.rangeLength }] },
        })

        // suppress unused variable warning
        void deletedLines
      }
    },
    [enqueue, resetIdleTimer],
  )

  return { onEditorChange }
}
