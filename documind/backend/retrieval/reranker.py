"""Cross-encoder reranking using sentence-transformers (fully local)."""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from sentence_transformers import CrossEncoder
import config

_model: CrossEncoder | None = None


def get_reranker() -> CrossEncoder:
    global _model
    if _model is None:
        _model = CrossEncoder(config.CROSS_ENCODER_MODEL)
    return _model


def rerank(query: str, chunks: list[dict]) -> list[dict]:
    """
    chunks: list of dicts with at least 'text' and any other metadata.
    Returns chunks sorted by rerank score descending, with 'rerank_score' added.
    """
    if not chunks:
        return []

    reranker = get_reranker()
    pairs = [(query, c["text"]) for c in chunks]
    scores = reranker.predict(pairs)

    for chunk, score in zip(chunks, scores):
        chunk["rerank_score"] = float(score)

    return sorted(chunks, key=lambda c: c["rerank_score"], reverse=True)
