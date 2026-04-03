"""Post-generation citation validator — ensures every [DocName, p.N] was retrieved."""
from __future__ import annotations
import re
from backend.models.schemas import CitationMarker, RetrievedChunk, FinalAnswer


def validate_citations(
    answer_text: str,
    retrieved_chunks: list[RetrievedChunk],
) -> tuple[list[CitationMarker], list[CitationMarker]]:
    """
    Returns (verified_citations, unverified_citations).
    A citation is verified if a chunk with matching doc_name + page_number was retrieved.
    """
    pattern = r'\[([^\]]+),\s*p\.(\d+)\]'
    matches = re.findall(pattern, answer_text)

    # Build lookup set from retrieved chunks
    retrieved_set = {
        (rc.chunk.doc_name, rc.chunk.page_number): rc.chunk.chunk_id
        for rc in retrieved_chunks
    }

    verified: list[CitationMarker] = []
    unverified: list[CitationMarker] = []
    seen: set[tuple[str, int]] = set()

    for doc_name, page_str in matches:
        key = (doc_name.strip(), int(page_str))
        if key in seen:
            continue
        seen.add(key)

        chunk_id = retrieved_set.get(key, "")
        marker = CitationMarker(
            doc_name=doc_name.strip(),
            page_number=int(page_str),
            chunk_id=chunk_id,
            verified=bool(chunk_id),
        )
        if chunk_id:
            verified.append(marker)
        else:
            unverified.append(marker)

    return verified, unverified


def compute_confidence(
    retrieved_chunks: list[RetrievedChunk],
    verified_citations: list[CitationMarker],
    total_citations: int,
) -> float:
    """
    Confidence score 0-1 based on:
    - Average rerank score of top chunks
    - Citation verification rate
    """
    if not retrieved_chunks:
        return 0.0

    # Rerank score component (normalized to 0-1 via sigmoid approximation)
    scores = [rc.rerank_score or rc.relevance_score for rc in retrieved_chunks[:5]]
    avg_score = sum(scores) / len(scores) if scores else 0.0
    # Cross-encoder scores can be negative; normalize with sigmoid
    import math
    normalized_score = 1 / (1 + math.exp(-avg_score))

    # Citation accuracy component
    if total_citations > 0:
        citation_rate = len(verified_citations) / total_citations
    else:
        citation_rate = 1.0

    return round((normalized_score * 0.6 + citation_rate * 0.4), 3)
