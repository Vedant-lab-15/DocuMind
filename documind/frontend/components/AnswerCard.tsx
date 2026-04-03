'use client'
import { useState } from 'react'
import { FinalAnswer, CitationMarker } from '../lib/api'

interface Props {
  answer: FinalAnswer
  onCitationClick: (chunkId: string) => void
}

function renderAnswerWithCitations(
  text: string,
  verified: Set<string>,
  onCitationClick: (chunkId: string) => void,
  chunkIdMap: Map<string, string>
) {
  const parts = text.split(/(\[[^\]]+,\s*p\.\d+\])/g)
  return parts.map((part, i) => {
    const match = part.match(/^\[([^\]]+),\s*p\.(\d+)\]$/)
    if (match) {
      const key = `${match[1].trim()}::${match[2]}`
      const chunkId = chunkIdMap.get(key) || ''
      const isVerified = verified.has(key)
      return (
        <span
          key={i}
          className="mono"
          onClick={() => chunkId && onCitationClick(chunkId)}
          style={{
            color: isVerified ? '#1d4ed8' : '#b45309',
            textDecoration: 'underline',
            cursor: chunkId ? 'pointer' : 'default',
            fontSize: 12,
          }}
          title={isVerified ? 'Verified source passage' : 'Citation not verified in retrieved passages'}
        >
          {part}
        </span>
      )
    }
    return <span key={i}>{part}</span>
  })
}

export default function AnswerCard({ answer, onCitationClick }: Props) {
  const [showSteps, setShowSteps] = useState(false)

  const verifiedKeys = new Set(
    answer.citations.map(c => `${c.doc_name}::${c.page_number}`)
  )
  const chunkIdMap = new Map<string, string>([
    ...answer.citations.map(c => [`${c.doc_name}::${c.page_number}`, c.chunk_id] as [string, string]),
    ...answer.unverified_citations.map(c => [`${c.doc_name}::${c.page_number}`, c.chunk_id] as [string, string]),
  ])

  const confidence = Math.round(answer.confidence_score * 100)

  return (
    <div style={{
      background: '#fff', border: '1px solid #e5e7eb', borderRadius: 4,
      padding: '16px 20px', marginBottom: 12,
    }}>
      {/* Confidence bar */}
      <div style={{ marginBottom: 14 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
          <span style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.08em', color: '#6b7280' }}>
            Retrieval confidence
          </span>
          <span style={{ fontSize: 11, color: '#374151', fontWeight: 500 }}>{confidence}%</span>
        </div>
        <div style={{ height: 3, background: '#f3f4f6', borderRadius: 2 }}>
          <div style={{
            height: '100%', borderRadius: 2,
            width: `${confidence}%`,
            background: confidence > 70 ? '#15803d' : confidence > 40 ? '#1d4ed8' : '#b45309',
            transition: 'width 0.4s ease',
          }} />
        </div>
      </div>

      {/* Answer text */}
      <div style={{ fontSize: 15, lineHeight: 1.8, color: '#111827', marginBottom: 14 }}>
        {renderAnswerWithCitations(answer.answer, verifiedKeys, onCitationClick, chunkIdMap)}
      </div>

      {/* Unverified citation warning */}
      {answer.unverified_citations.length > 0 && (
        <div style={{
          fontSize: 11, color: '#b45309', padding: '6px 10px',
          background: '#fffbeb', border: '1px solid #fde68a', borderRadius: 3, marginBottom: 10,
        }}>
          {answer.unverified_citations.length} citation{answer.unverified_citations.length > 1 ? 's' : ''} could not be verified against retrieved passages
        </div>
      )}

      {/* Reasoning steps toggle */}
      {answer.sub_questions.length > 0 && (
        <div>
          <button
            onClick={() => setShowSteps(s => !s)}
            style={{
              background: 'none', border: 'none', padding: 0,
              fontSize: 11, color: '#6b7280', cursor: 'pointer',
              textTransform: 'uppercase', letterSpacing: '0.08em',
              display: 'flex', alignItems: 'center', gap: 4,
            }}
          >
            <span style={{ fontSize: 10 }}>{showSteps ? '▼' : '▶'}</span>
            Reasoning steps ({answer.sub_questions.length})
          </button>

          {showSteps && (
            <div style={{ marginTop: 10, borderTop: '1px solid #f3f4f6', paddingTop: 10 }}>
              {answer.sub_questions.map((sq, i) => (
                <div key={i} style={{ marginBottom: 12 }}>
                  <div style={{ fontSize: 12, fontWeight: 500, color: '#374151', marginBottom: 4 }}>
                    {i + 1}. {sq.question}
                  </div>
                  <div style={{ fontSize: 13, color: '#6b7280', lineHeight: 1.6 }}>
                    {sq.answer}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
