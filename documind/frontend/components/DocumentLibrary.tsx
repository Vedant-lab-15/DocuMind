'use client'
import { useRef, useState } from 'react'
import { DocRecord, ingestDocuments, IngestionProgress } from '../lib/api'

interface Props {
  sessionId: string
  documents: DocRecord[]
  selectedDocs: Set<string>
  onToggleDoc: (docId: string) => void
  onIngested: (progress: IngestionProgress[]) => void
  totalChunks: number
  totalSize: number
}

const TYPE_COLORS: Record<string, string> = {
  contract: '#1d4ed8',
  report: '#15803d',
  research: '#7c3aed',
  manual: '#b45309',
  other: '#6b7280',
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function DocumentLibrary({
  sessionId, documents, selectedDocs, onToggleDoc, onIngested, totalChunks, totalSize,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)

  async function handleFiles(files: FileList | File[]) {
    const arr = Array.from(files).filter(f =>
      f.name.endsWith('.pdf') || f.name.endsWith('.docx') || f.name.endsWith('.txt')
    )
    if (!arr.length) return
    setUploading(true)
    setUploadError(null)
    try {
      const results = await ingestDocuments(sessionId, arr)
      onIngested(results)
    } catch (e: any) {
      setUploadError(e.message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <aside style={{
      width: 280, minWidth: 280, background: '#fff',
      borderRight: '1px solid #e5e7eb', display: 'flex',
      flexDirection: 'column', height: '100vh', overflow: 'hidden',
    }}>
      {/* Header */}
      <div style={{ padding: '16px 16px 12px', borderBottom: '1px solid #e5e7eb' }}>
        <div style={{ fontSize: 13, fontWeight: 600, color: '#111827', marginBottom: 2 }}>
          Document Library
        </div>
        <div style={{ fontSize: 11, color: '#6b7280' }}>
          {documents.length} document{documents.length !== 1 ? 's' : ''} &middot;{' '}
          {totalChunks} chunks &middot; {formatBytes(totalSize)}
        </div>
      </div>

      {/* Upload zone */}
      <div
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={e => { e.preventDefault(); setDragging(false); handleFiles(e.dataTransfer.files) }}
        onClick={() => inputRef.current?.click()}
        style={{
          margin: 12, padding: '14px 12px', border: `1.5px dashed ${dragging ? '#1d4ed8' : '#d1d5db'}`,
          borderRadius: 4, cursor: 'pointer', textAlign: 'center',
          background: dragging ? '#eff6ff' : '#f9fafb',
          transition: 'all 0.15s',
        }}
      >
        <input
          ref={inputRef} type="file" multiple accept=".pdf,.docx,.txt"
          style={{ display: 'none' }}
          onChange={e => e.target.files && handleFiles(e.target.files)}
        />
        {uploading ? (
          <span style={{ fontSize: 12, color: '#6b7280' }}>Processing...</span>
        ) : (
          <>
            <div style={{ fontSize: 12, color: '#374151', marginBottom: 2 }}>
              Drop files or click to upload
            </div>
            <div style={{ fontSize: 11, color: '#9ca3af' }}>PDF, DOCX, TXT — up to 50MB each</div>
          </>
        )}
      </div>

      {uploadError && (
        <div style={{ margin: '0 12px 8px', fontSize: 11, color: '#b45309', padding: '6px 8px', background: '#fffbeb', border: '1px solid #fde68a', borderRadius: 3 }}>
          {uploadError}
        </div>
      )}

      {/* Document list */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '4px 0' }}>
        {documents.length === 0 && (
          <div style={{ padding: '24px 16px', textAlign: 'center', color: '#9ca3af', fontSize: 12 }}>
            No documents ingested
          </div>
        )}
        {documents.map(doc => (
          <DocRow
            key={doc.doc_id}
            doc={doc}
            selected={selectedDocs.has(doc.doc_id)}
            onToggle={() => onToggleDoc(doc.doc_id)}
          />
        ))}
      </div>

      {/* Corpus counter */}
      <div style={{
        padding: '10px 16px', borderTop: '1px solid #e5e7eb',
        fontSize: 11, color: '#6b7280',
      }}>
        <span style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.08em' }}>
          Active corpus
        </span>
        <div style={{ marginTop: 2, color: '#374151', fontSize: 12 }}>
          {selectedDocs.size || documents.length} documents &middot; {totalChunks} chunks &middot; {formatBytes(totalSize)}
        </div>
      </div>
    </aside>
  )
}

function DocRow({ doc, selected, onToggle }: { doc: DocRecord; selected: boolean; onToggle: () => void }) {
  const [hovered, setHovered] = useState(false)
  const type = doc.summary?.document_type || 'other'
  const color = TYPE_COLORS[type] || '#6b7280'

  return (
    <div
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        display: 'flex', alignItems: 'flex-start', gap: 8,
        padding: '8px 12px', cursor: 'pointer',
        background: hovered ? '#f9fafb' : 'transparent',
        borderBottom: '1px solid #f3f4f6',
      }}
    >
      <input
        type="checkbox" checked={selected} onChange={onToggle}
        style={{ marginTop: 3, accentColor: '#1d4ed8', cursor: 'pointer' }}
      />
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 2 }}>
          <span style={{
            width: 6, height: 6, borderRadius: '50%', flexShrink: 0,
            background: doc.status === 'ready' ? '#15803d' : doc.status === 'error' ? '#dc2626' : '#f59e0b',
          }} />
          <span style={{
            fontSize: 13, fontWeight: 500, color: '#111827',
            overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
          }}>
            {doc.filename}
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <span style={{
            fontSize: 10, padding: '1px 5px', borderRadius: 2,
            border: `1px solid ${color}`, color, fontWeight: 500,
          }}>
            {type}
          </span>
          <span style={{ fontSize: 11, color: '#9ca3af' }}>
            {doc.page_count}p &middot; {doc.chunk_count} chunks
          </span>
        </div>
      </div>
    </div>
  )
}
