'use client'
import { RetrievedChunk } from '../lib/api'

interface Props {
  chunk: RetrievedChunk
  highlighted: boolean
  onClick: () => void
}

export default function ChunkCard({ chunk, highlighted, onClick }: Props) {
  const score = chunk.rerank_score !== null ? chunk.rerank_score : chunk.relevance_score
  // Normalize rerank score (cross-encoder) to 0-1 via sigmoid
  const normalized = chunk.rerank_score !== null
    ? 1 / (1 + Math.exp(-chunk.rerank_score))
    : Math.max(0, Math.min(1, chunk.relevance_score))
  const pct = Math.round(normalized * 100)

  return (
    <div
      id={`chunk-${chunk.chunk.chunk_id}`}
      onClick={onClick}
      style={{
        background: highlighted ? '#eff6ff' : '#fff',
        border: `1px solid ${highlighted ? '#1d4ed8' : '#e5e7eb'}`,
        borderRadius: 4,
        padding: '10px 12px',
        marginBottom: 8,
        cursor: 'pointer',
        transition: 'all 0.15s',
      }}
    >
      {/* Meta */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 }}>
        <div>
          <div style={{ fontSize: 12, fontWeight: 500, color: '#111827' }}>
            {chunk.chunk.doc_name}
          </div>
          <div style={{ fontSize: 11, color: '#6b7280', marginTop: 1 }}>
            p.{chunk.chunk.page_number}
            {chunk.chunk.section_heading && ` · ${chunk.chunk.section_heading}`}
          </div>
        </div>
        <span style={{ fontSize: 11, color: '#6b7280', whiteSpace: 'nowrap', marginLeft: 8 }}>
          {pct}%
        </span>
      </div>

      {/* Relevance bar */}
      <div style={{ height: 2, background: '#f3f4f6', borderRadius: 1, marginBottom: 8 }}>
        <div style={{
          height: '100%', borderRadius: 1,
          width: `${pct}%`,
          background: '#1d4ed8',
        }} />
      </div>

      {/* Passage text */}
      <div style={{
        fontSize: 12, color: '#374151', lineHeight: 1.6,
        display: '-webkit-box', WebkitLineClamp: 4,
        WebkitBoxOrient: 'vertical', overflow: 'hidden',
      }}>
        {chunk.chunk.text}
      </div>
    </div>
  )
}
