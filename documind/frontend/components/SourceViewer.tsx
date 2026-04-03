'use client'
import { RetrievedChunk } from '../lib/api'
import ChunkCard from './ChunkCard'

interface Props {
  chunks: RetrievedChunk[]
  highlightedChunkId: string | null
  onChunkClick: (chunkId: string) => void
}

export default function SourceViewer({ chunks, highlightedChunkId, onChunkClick }: Props) {
  return (
    <aside style={{
      width: 320, minWidth: 320, background: '#fff',
      borderLeft: '1px solid #e5e7eb', display: 'flex',
      flexDirection: 'column', height: '100vh', overflow: 'hidden',
    }}>
      <div style={{ padding: '16px 16px 12px', borderBottom: '1px solid #e5e7eb' }}>
        <div style={{ fontSize: 13, fontWeight: 600, color: '#111827', marginBottom: 2 }}>
          Source Passages
        </div>
        <div style={{ fontSize: 11, color: '#6b7280' }}>
          {chunks.length} passage{chunks.length !== 1 ? 's' : ''} retrieved
        </div>
      </div>

      <div style={{ flex: 1, overflowY: 'auto', padding: 12 }}>
        {chunks.length === 0 && (
          <div style={{ textAlign: 'center', color: '#9ca3af', fontSize: 12, paddingTop: 32 }}>
            Run an analysis to see source passages
          </div>
        )}
        {chunks.map(rc => (
          <ChunkCard
            key={rc.chunk.chunk_id}
            chunk={rc}
            highlighted={rc.chunk.chunk_id === highlightedChunkId}
            onClick={() => onChunkClick(rc.chunk.chunk_id)}
          />
        ))}
      </div>
    </aside>
  )
}
