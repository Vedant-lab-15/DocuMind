"""RAGAS-style evaluation metrics — fully local, no cloud API."""
from __future__ import annotations
import re
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from backend.retrieval.embedder import embed_query
import config


def _llm() -> ChatOllama:
    return ChatOllama(
        model=config.OLLAMA_MODEL,
        base_url=config.OLLAMA_BASE_URL,
        temperature=0,
    )


def answer_faithfulness(answer: str, retrieved_passages: list[str]) -> float:
    """What % of claims in the answer are supported by retrieved chunks? (LLM judge)"""
    if not answer or not retrieved_passages:
        return 0.0

    context = "\n\n---\n\n".join(retrieved_passages[:10])
    system = """You are an evaluation judge. Given an answer and source passages, 
identify each factual claim in the answer and determine if it is supported by the passages.

Respond with JSON: {"supported": N, "total": M} where N is supported claims and M is total claims."""

    try:
        response = _llm().invoke([
            SystemMessage(content=system),
            HumanMessage(content=f"Answer:\n{answer}\n\nSource passages:\n{context}"),
        ])
        text = response.content
        import json
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0:
            data = json.loads(text[start:end])
            total = data.get("total", 1)
            supported = data.get("supported", 0)
            return round(supported / max(total, 1), 3)
    except Exception:
        pass
    return 0.5


def answer_relevance(question: str, answer: str) -> float:
    """Cosine similarity between question and answer embeddings."""
    import numpy as np
    try:
        q_emb = embed_query(question)
        a_emb = embed_query(answer)
        q = np.array(q_emb)
        a = np.array(a_emb)
        score = float(np.dot(q, a) / (np.linalg.norm(q) * np.linalg.norm(a) + 1e-9))
        return round(max(0.0, min(1.0, score)), 3)
    except Exception:
        return 0.0


def context_precision(question: str, passages: list[str]) -> float:
    """LLM judge: what fraction of retrieved passages are actually relevant?"""
    if not passages:
        return 0.0

    system = """You are an evaluation judge. For each passage, determine if it is 
relevant to answering the question. Score each as: relevant, partially, or irrelevant.

Respond with JSON array: [{"passage_index": 0, "score": "relevant|partially|irrelevant"}, ...]"""

    try:
        import json
        passages_text = "\n\n".join(f"[{i}] {p[:500]}" for i, p in enumerate(passages))
        response = _llm().invoke([
            SystemMessage(content=system),
            HumanMessage(content=f"Question: {question}\n\nPassages:\n{passages_text}"),
        ])
        text = response.content
        start = text.find("[")
        end = text.rfind("]") + 1
        if start >= 0:
            data = json.loads(text[start:end])
            score_map = {"relevant": 1.0, "partially": 0.5, "irrelevant": 0.0}
            scores = [score_map.get(item.get("score", "irrelevant"), 0.0) for item in data]
            return round(sum(scores) / max(len(scores), 1), 3)
    except Exception:
        pass
    return 0.5


def citation_accuracy(answer: str, retrieved_chunk_ids: list[str], chunk_id_map: dict[str, str]) -> float:
    """Deterministic: what % of [DocName, p.N] citations reference a retrieved chunk?"""
    pattern = r'\[([^\]]+),\s*p\.(\d+)\]'
    matches = re.findall(pattern, answer)
    if not matches:
        return 1.0  # no citations = trivially accurate

    verified = 0
    for doc_name, page_str in matches:
        key = f"{doc_name.strip()}::{page_str}"
        if key in chunk_id_map and chunk_id_map[key] in retrieved_chunk_ids:
            verified += 1

    return round(verified / len(matches), 3)
