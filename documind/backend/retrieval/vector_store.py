"""Qdrant vector store wrapper — namespaced by session_id."""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, Filter,
    FieldCondition, MatchValue, ScoredPoint,
)
import config

_client: QdrantClient | None = None


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(host=config.QDRANT_HOST, port=config.QDRANT_PORT)
    return _client


def _collection(session_id: str, level: str) -> str:
    """level: 'chunks' or 'docs'"""
    return f"{config.QDRANT_COLLECTION_PREFIX}_{session_id}_{level}"


def ensure_collections(session_id: str) -> None:
    client = get_client()
    for level in ("chunks", "docs"):
        name = _collection(session_id, level)
        existing = [c.name for c in client.get_collections().collections]
        if name not in existing:
            client.create_collection(
                collection_name=name,
                vectors_config=VectorParams(size=config.EMBED_DIM, distance=Distance.COSINE),
            )


def upsert_chunks(session_id: str, chunks: list[dict]) -> None:
    """chunks: list of {chunk_id, embedding, payload}"""
    client = get_client()
    name = _collection(session_id, "chunks")
    points = [
        PointStruct(id=c["chunk_id"], vector=c["embedding"], payload=c["payload"])
        for c in chunks
    ]
    client.upsert(collection_name=name, points=points)


def upsert_doc_summary(session_id: str, doc_id: str, embedding: list[float], payload: dict) -> None:
    client = get_client()
    name = _collection(session_id, "docs")
    # Use hash of doc_id as integer point id
    point_id = abs(hash(doc_id)) % (2**63)
    client.upsert(
        collection_name=name,
        points=[PointStruct(id=point_id, vector=embedding, payload={**payload, "doc_id": doc_id})],
    )


def search_docs(session_id: str, query_embedding: list[float], top_k: int = 3) -> list[ScoredPoint]:
    client = get_client()
    name = _collection(session_id, "docs")
    try:
        return client.search(collection_name=name, query_vector=query_embedding, limit=top_k)
    except Exception:
        return []


def search_chunks(
    session_id: str,
    query_embedding: list[float],
    top_n: int = 5,
    doc_ids: list[str] | None = None,
) -> list[ScoredPoint]:
    client = get_client()
    name = _collection(session_id, "chunks")

    query_filter = None
    if doc_ids:
        query_filter = Filter(
            should=[
                FieldCondition(key="doc_id", match=MatchValue(value=did))
                for did in doc_ids
            ]
        )

    try:
        return client.search(
            collection_name=name,
            query_vector=query_embedding,
            query_filter=query_filter,
            limit=top_n,
        )
    except Exception:
        return []


def delete_session(session_id: str) -> None:
    client = get_client()
    for level in ("chunks", "docs"):
        name = _collection(session_id, level)
        try:
            client.delete_collection(name)
        except Exception:
            pass


def list_session_docs(session_id: str) -> list[dict]:
    """Return all doc payloads stored in the docs collection."""
    client = get_client()
    name = _collection(session_id, "docs")
    try:
        results, _ = client.scroll(collection_name=name, limit=100, with_payload=True)
        return [r.payload for r in results]
    except Exception:
        return []
