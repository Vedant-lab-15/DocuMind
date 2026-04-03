"""Two-level retrieval: document routing → chunk retrieval → reranking."""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from backend.retrieval import embedder, vector_store, reranker
from backend.models.schemas import Chunk, RetrievedChunk
import config


def retrieve(
    session_id: str,
    query: str,
    doc_filter: list[str] | None = None,
) -> list[RetrievedChunk]:
    """
    Full two-level retrieval pipeline for a single query.
    doc_filter: optional list of doc_ids to restrict scope.
    """
    query_embedding = embedder.embed_query(query)

    # Level 1: find top-K relevant documents by summary similarity
    if doc_filter:
        relevant_doc_ids = doc_filter
    else:
        doc_hits = vector_store.search_docs(
            session_id, query_embedding, top_k=config.LEVEL1_TOP_K_DOCS
        )
        relevant_doc_ids = [h.payload.get("doc_id") for h in doc_hits if h.payload]

    if not relevant_doc_ids:
        # Fallback: search all chunks without doc filter
        relevant_doc_ids = None

    # Level 2: retrieve top-N chunks per document
    chunk_hits = vector_store.search_chunks(
        session_id,
        query_embedding,
        top_n=config.LEVEL2_TOP_N_CHUNKS * (len(relevant_doc_ids) if relevant_doc_ids else 3),
        doc_ids=relevant_doc_ids,
    )

    if not chunk_hits:
        return []

    # Build raw chunk dicts for reranker
    raw_chunks = []
    for hit in chunk_hits:
        p = hit.payload or {}
        raw_chunks.append({
            "chunk_id": p.get("chunk_id", ""),
            "doc_id": p.get("doc_id", ""),
            "doc_name": p.get("doc_name", ""),
            "session_id": session_id,
            "text": p.get("text", ""),
            "page_number": p.get("page_number", 1),
            "paragraph_index": p.get("paragraph_index", 0),
            "section_heading": p.get("section_heading"),
            "token_count": p.get("token_count", 0),
            "relevance_score": hit.score,
        })

    # Rerank (always runs)
    reranked = reranker.rerank(query, raw_chunks)
    top_chunks = reranked[:config.RERANK_TOP_K]

    results = []
    for c in top_chunks:
        chunk = Chunk(
            chunk_id=c["chunk_id"],
            doc_id=c["doc_id"],
            doc_name=c["doc_name"],
            session_id=session_id,
            text=c["text"],
            page_number=c["page_number"],
            paragraph_index=c["paragraph_index"],
            section_heading=c.get("section_heading"),
            token_count=c["token_count"],
        )
        results.append(RetrievedChunk(
            chunk=chunk,
            relevance_score=c["relevance_score"],
            rerank_score=c.get("rerank_score"),
        ))

    return results
