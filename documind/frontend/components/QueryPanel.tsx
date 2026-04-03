'use client'
import { useState, useRef, useEffect } from 'react'
import { FinalAnswer, queryDocuments } from '../lib/api'
import AnswerCard from './AnswerCard'
import ContradictionAlert from './ContradictionAlert'
import ExportButton from './ExportButton'

interface Props {
  sessionId: string
  selectedDocs: Set<string>
  onNewAnswer: (answer: FinalAnswer) => void
  queryHistory: FinalAnswer[]
  corpusName: string
}

export default function QueryPanel({
  sessionId, selectedDocs, onNewAnswer, queryHistory, corpusName,
}: Props) {
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [activeAnswer, setActiveAnswer] = useState<FinalAnswer | null>(null)
  const [highlightedChunkId, setHighlightedChunkId] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // Expose highlighted chunk to parent via callback
  useEffect(() => {
    if (highlightedChunkId) {
      const el = document.getElementById(`chunk-${highlightedChunkId}`)
      el?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }
  }, [highlightedChunkId])

  async function handleAnalyze() {
    if (!question.trim() || loading) return
    setLoading(true)
    setError(null)
    try {
      const docFilter = selectedDocs.size > 0 ? Array.from(selectedDocs) : undefined
      const result = await queryDocuments(sessionId, question.trim(), docFilter)
      setActiveAnswer(result)
      onNewAnswer(result)
      setQuestion('')
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleAnalyze()
    }
  }

  const displayAnswer = activeAnswer

  return (
    <main style={{
      flex: 1, display: 'flex', flexDirection: 'column',
      height: '100vh', overflow: 'hidden', background: '#f8f9fa',
    }}>
      {/* Top bar */}
      <div style={{
        padding: '12px 20px', background: '#fff',
        borderBottom: '1px solid #e5e7eb',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      }}>
        <div>
          <span style={{ fontSize: 15, fontWeight: 600, color: '#111827' }}>DocuMind</span>
          <span style={{ fontSize: 12, color: '#6b7280', marginLeft: 10 }}>
            Document Intelligence Platform
          </span>
        </div>
        <ExportButton
          sessionId={sessionId}
          corpusName={corpusName}
          disabled={queryHistory.length === 0}
        />
      </div>

      {/* Query input */}
      <div style={{ padding: '16px 20px', background: '#fff', borderBottom: '1px solid #e5e7eb' }}>
        <div style={{ display: 'flex', gap: 8 }}>
          <input
            ref={inputRef}
            value={question}
            onChange={e => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Enter a question to analyze across documents..."
            disabled={loading}
            style={{
              flex: 1, padding: '8px 12px',
              border: '1px solid #e5e7eb', borderRadius: 4,
              fontSize: 14, color: '#111827', background: '#fff',
              outline: 'none',
            }}
          />
          <button
            onClick={handleAnalyze}
            disabled={loading || !question.trim()}
            style={{
              padding: '8px 18px',
              background: loading || !question.trim() ? '#f3f4f6' : '#1d4ed8',
              color: loading || !question.trim() ? '#9ca3af' : '#fff',
              border: 'none', borderRadius: 4,
              fontSize: 13, fontWeight: 500,
              cursor: loading || !question.trim() ? 'not-allowed' : 'pointer',
              transition: 'background 0.15s',
              whiteSpace: 'nowrap',
            }}
          >
            {loading ? 'Analyzing...' : 'Analyze'}
          </button>
        </div>
        {error && (
          <div style={{ fontSize: 12, color: '#b45309', marginTop: 6 }}>{error}</div>
        )}
      </div>

      {/* Answer area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '16px 20px' }}>
        {displayAnswer && (
          <>
            <ContradictionAlert report={displayAnswer.contradiction_report} />
            <AnswerCard
              answer={displayAnswer}
              onCitationClick={id => setHighlightedChunkId(id)}
            />
          </>
        )}

        {/* Query history */}
        {queryHistory.length > 0 && (
          <div style={{ marginTop: 20 }}>
            <div style={{
              fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.08em',
              color: '#6b7280', marginBottom: 8,
            }}>
              Query log
            </div>
            {queryHistory.map((q, i) => (
              <div
                key={q.query_id}
                onClick={() => setActiveAnswer(q)}
                style={{
                  padding: '7px 10px', cursor: 'pointer',
                  borderRadius: 3, marginBottom: 2,
                  background: activeAnswer?.query_id === q.query_id ? '#eff6ff' : 'transparent',
                  border: '1px solid',
                  borderColor: activeAnswer?.query_id === q.query_id ? '#bfdbfe' : 'transparent',
                  display: 'flex', alignItems: 'baseline', gap: 8,
                }}
              >
                <span style={{ fontSize: 11, color: '#9ca3af', minWidth: 18 }}>{queryHistory.length - i}.</span>
                <span style={{ fontSize: 13, color: '#374151' }}>{q.question}</span>
              </div>
            ))}
          </div>
        )}

        {queryHistory.length === 0 && !displayAnswer && (
          <div style={{ textAlign: 'center', paddingTop: 60, color: '#9ca3af' }}>
            <div style={{ fontSize: 13, marginBottom: 6 }}>No analyses run yet</div>
            <div style={{ fontSize: 12 }}>Upload documents and enter a question above</div>
          </div>
        )}
      </div>
    </main>
  )
}
