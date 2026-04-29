import Editor, { type OnChange, type OnMount } from '@monaco-editor/react'
import { useRef, useCallback } from 'react'
import { useEditorWebSocket } from '../hooks/useEditorWebSocket'

interface CodeEditorProps {
  sessionId: string | null
  language: string
  value: string
  onChange: (value: string) => void
  readOnly?: boolean
}

const MONACO_LANGUAGE_MAP: Record<string, string> = {
  python: 'python',
  javascript: 'javascript',
  typescript: 'typescript',
  java: 'java',
  cpp: 'cpp',
  c: 'c',
  go: 'go',
  ruby: 'ruby',
  rust: 'rust',
}

export function CodeEditor({ sessionId, language, value, onChange, readOnly = false }: CodeEditorProps) {
  const editorRef = useRef<Parameters<OnMount>[0] | null>(null)
  const { onEditorChange } = useEditorWebSocket(sessionId)

  const handleMount: OnMount = useCallback((editor) => {
    editorRef.current = editor
  }, [])

  const handleChange: OnChange = useCallback(
    (newValue, event) => {
      const val = newValue ?? ''
      onChange(val)

      // Extract change details for WebSocket streaming
      const changes = event.changes.map((c: { text: string; rangeLength: number }) => ({
        text: c.text,
        rangeLength: c.rangeLength,
      }))
      onEditorChange(val, changes)
    },
    [onChange, onEditorChange],
  )

  return (
    <Editor
      height="100%"
      language={MONACO_LANGUAGE_MAP[language] ?? 'plaintext'}
      value={value}
      theme="vs-dark"
      onChange={handleChange}
      onMount={handleMount}
      options={{
        fontSize: 14,
        fontFamily: 'JetBrains Mono, Fira Code, monospace',
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        wordWrap: 'on',
        readOnly,
        tabSize: 4,
        automaticLayout: true,
        padding: { top: 12, bottom: 12 },
      }}
    />
  )
}
