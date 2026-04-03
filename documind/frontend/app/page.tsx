'use client'
import { useState, useEffect, useCallback } from 'react'
import DocumentLibrary from '../components/DocumentLibrary'
import QueryPanel from '../components/QueryPanel'
import SourceViewer from '../components/SourceViewer'
import { DocRecord, FinalAnswer, IngestionProgress, listDocuments } from '../lib/api'

// Stable session ID per browser tab
function getSessionId(): string {
  if (typeof window === 'undefined') return 'default'
  let id = sessionStorage.getItem('documind_session')
  if (!id) {
    id = `session_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
    sessionStorage.setItem('documind_session', id)
  }
  return id
}

export default function Home() {
  const [sessionId] = useState(getSessionId)
  const [documents, setDocuments] = useState<DocRecord[]>([])
  const [selectedDocs, setSelectedDocs] = useState<Set<string>>(new Set())
  const [queryHistory, setQueryHistory] = useState<FinalAnswer[]>([])
  const [activeChunks, setActiveChunks] = useState<FinalAnswer['retrieved_chunks']>([])
  const [highlightedChunkId, setHighlightedChunkId] = useState<string | null>(null)

  // Load existing documents on mount
  useEffect(() => {
    listDocuments(sessionId).then(docs => {
      if (docs.length > 0) setDocuments(docs)
    })
  }, [sessionId])

  function handleIngested(progress: IngestionProgress[]) {
    // Refresh document list from backend
    listDocuments(sessionId).then(docs => setDocuments(docs))
  }

  function handleToggleDoc(docId: string) {
    setSelectedDocs(prev => {
      const next = new Set(prev)
      if (next.has(docId)) next.delete(docId)
      else next.add(docId)
      return next
    })
  }

  function handleNewAnswer(answer: FinalAnswer) {
    setQueryHistory(prev => [answer, ...prev])
    setActiveChunks(answer.retrieved_chunks)
  }

  const totalChunks = documents.reduce((s, d) => s + d.chunk_count, 0)
  const totalSize = documents.reduce((s, d) => s + d.file_size_bytes, 0)
  const corpusName = documents.length > 0
    ? `${documents.length} Document${documents.length > 1 ? 's' : ''}`
    : 'Document Corpus'

  return (
    <div style={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      <DocumentLibrary
        sessionId={sessionId}
        documents={documents}
        selectedDocs={selectedDocs}
        onToggleDoc={handleToggleDoc}
        onIngested={handleIngested}
        totalChunks={totalChunks}
        totalSize={totalSize}
      />
      <QueryPanel
        sessionId={sessionId}
        selectedDocs={selectedDocs}
        onNewAnswer={handleNewAnswer}
        queryHistory={queryHistory}
        corpusName={corpusName}
      />
      <SourceViewer
        chunks={activeChunks}
        highlightedChunkId={highlightedChunkId}
        onChunkClick={id => setHighlightedChunkId(id)}
      />
    </div>
  )
}
