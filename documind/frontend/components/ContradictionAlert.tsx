'use client'
import { useState } from 'react'
import { ContradictionReport } from '../lib/api'

interface Props {
  report: ContradictionReport
}

export default function ContradictionAlert({ report }: Props) {
  const [expanded, setExpanded] = useState(false)

  if (!report.has_contradictions || report.contradictions.length === 0) return null

  return (
    <div style={{
      borderLeft: '3px solid #b45309',
      background: '#fffbeb',
      border: '1px solid #fde68a',
      borderLeftWidth: 3,
      borderLeftColor: '#b45309',
      borderRadius: 4,
      marginBottom: 12,
      overflow: 'hidden',
    }}>
      <div
        onClick={() => setExpanded(e => !e)}
        style={{
          padding: '10px 14px', cursor: 'pointer',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{
            width: 8, height: 8, borderRadius: '50%', background: '#b45309', flexShrink: 0,
          }} />
          <span style={{ fontSize: 12, fontWeight: 500, color: '#92400e' }}>
            Conflicting claims detected
          </span>
          <span style={{
            fontSize: 11, padding: '1px 6px', background: '#fef3c7',
            border: '1px solid #fde68a', borderRadius: 10, color: '#92400e',
          }}>
            {report.contradictions.length}
          </span>
        </div>
        <span style={{ fontSize: 11, color: '#b45309' }}>{expanded ? '▲' : '▼'}</span>
      </div>

      {expanded && (
        <div style={{ borderTop: '1px solid #fde68a' }}>
          {report.contradictions.map((c, i) => (
            <div key={i} style={{ padding: '12px 14px', borderBottom: i < report.contradictions.length - 1 ? '1px solid #fef3c7' : 'none' }}>
              <div style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.08em', color: '#b45309', marginBottom: 8 }}>
                {c.topic}
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <div style={{ background: '#fff', border: '1px solid #fde68a', borderRadius: 3, padding: '8px 10px' }}>
                  <div style={{ fontSize: 11, color: '#6b7280', marginBottom: 4 }}>
                    <span className="mono">{c.doc_a_name}</span>, p.{c.doc_a_page}
                  </div>
                  <div style={{ fontSize: 13, color: '#374151', lineHeight: 1.5 }}>
                    &ldquo;{c.doc_a_passage}&rdquo;
                  </div>
                </div>
                <div style={{ background: '#fff', border: '1px solid #fde68a', borderRadius: 3, padding: '8px 10px' }}>
                  <div style={{ fontSize: 11, color: '#6b7280', marginBottom: 4 }}>
                    <span className="mono">{c.doc_b_name}</span>, p.{c.doc_b_page}
                  </div>
                  <div style={{ fontSize: 13, color: '#374151', lineHeight: 1.5 }}>
                    &ldquo;{c.doc_b_passage}&rdquo;
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
