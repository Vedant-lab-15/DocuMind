'use client'
import { useState } from 'react'
import { exportReport } from '../lib/api'

interface Props {
  sessionId: string
  corpusName: string
  disabled: boolean
}

export default function ExportButton({ sessionId, corpusName, disabled }: Props) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleExport() {
    setLoading(true)
    setError(null)
    try {
      const blob = await exportReport(sessionId, corpusName)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `documind_report_${new Date().toISOString().slice(0, 10)}.pdf`
      a.click()
      URL.revokeObjectURL(url)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <button
        onClick={handleExport}
        disabled={disabled || loading}
        style={{
          padding: '7px 14px',
          background: disabled || loading ? '#f3f4f6' : '#111827',
          color: disabled || loading ? '#9ca3af' : '#fff',
          border: '1px solid',
          borderColor: disabled || loading ? '#e5e7eb' : '#111827',
          borderRadius: 4,
          fontSize: 13,
          fontWeight: 500,
          cursor: disabled || loading ? 'not-allowed' : 'pointer',
          transition: 'all 0.15s',
        }}
      >
        {loading ? 'Generating...' : 'Export Report'}
      </button>
      {error && (
        <div style={{ fontSize: 11, color: '#b45309', marginTop: 4 }}>{error}</div>
      )}
    </div>
  )
}
