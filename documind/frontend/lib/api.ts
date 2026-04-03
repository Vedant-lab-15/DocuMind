const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface DocumentSummary {
  title: string
  domain: string
  key_topics: string[]
  document_type: string
}

export interface DocRecord {
  doc_id: string
  filename: string
  file_type: string
  page_count: number
  chunk_count: number
  file_size_bytes: number
  summary: DocumentSummary | null
  status: string
  ingested_at: string
}

export interface CitationMarker {
  doc_name: string
  page_number: number
  chunk_id: string
  verified: boolean
}

export interface SubQuestion {
  question: string
  answer: string
  citations: CitationMarker[]
  retrieved_chunk_ids: string[]
}

export interface Contradiction {
  doc_a_name: string
  doc_a_page: number
  doc_a_passage: string
  doc_b_name: string
  doc_b_page: number
  doc_b_passage: string
  topic: string
}

export interface ContradictionReport {
  contradictions: Contradiction[]
  has_contradictions: boolean
}

export interface ChunkRecord {
  chunk_id: string
  doc_id: string
  doc_name: string
  text: string
  page_number: number
  paragraph_index: number
  section_heading: string | null
  token_count: number
}

export interface RetrievedChunk {
  chunk: ChunkRecord
  relevance_score: number
  rerank_score: number | null
}

export interface FinalAnswer {
  question: string
  answer: string
  citations: CitationMarker[]
  unverified_citations: CitationMarker[]
  sub_questions: SubQuestion[]
  contradiction_report: ContradictionReport
  retrieved_chunks: RetrievedChunk[]
  confidence_score: number
  session_id: string
  query_id: string
  created_at: string
}

export interface IngestionProgress {
  doc_id: string
  filename: string
  status: string
  pages_processed: number
  chunks_created: number
  elapsed_seconds: number
  error: string | null
}

export async function ingestDocuments(
  sessionId: string,
  files: File[]
): Promise<IngestionProgress[]> {
  const form = new FormData()
  form.append('session_id', sessionId)
  for (const f of files) form.append('files', f)

  const res = await fetch(`${BASE}/ingest`, { method: 'POST', body: form })
  if (!res.ok) throw new Error(await res.text())
  const data = await res.json()
  return data.results
}

export async function queryDocuments(
  sessionId: string,
  question: string,
  docFilter?: string[]
): Promise<FinalAnswer> {
  const res = await fetch(`${BASE}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, question, doc_filter: docFilter }),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function listDocuments(sessionId: string): Promise<DocRecord[]> {
  const res = await fetch(`${BASE}/session/${sessionId}/documents`)
  if (!res.ok) return []
  const data = await res.json()
  return data.documents
}

export async function exportReport(
  sessionId: string,
  corpusName: string
): Promise<Blob> {
  const res = await fetch(`${BASE}/report`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, corpus_name: corpusName }),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.blob()
}

export async function clearSession(sessionId: string): Promise<void> {
  await fetch(`${BASE}/session/${sessionId}`, { method: 'DELETE' })
}
