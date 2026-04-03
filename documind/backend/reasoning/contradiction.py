"""Contradiction detection across retrieved passages."""
from __future__ import annotations
import json
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from backend.models.schemas import RetrievedChunk, Contradiction, ContradictionReport
import config

_SYSTEM = """You are a fact-checking analyst. Review the following passages from 
different documents and identify any contradictions — cases where two passages make 
conflicting claims about the same fact, figure, date, or assertion.

For each contradiction found, respond with a JSON array entry:
{
  "doc_a_name": "exact document name",
  "doc_a_page": page_number_integer,
  "doc_a_passage": "exact quote from document A",
  "doc_b_name": "exact document name", 
  "doc_b_page": page_number_integer,
  "doc_b_passage": "exact quote from document B",
  "topic": "brief description of what they contradict about"
}

Respond with ONLY a JSON array. If no contradictions exist, respond with: []

Be precise — only flag genuine factual contradictions, not differences in emphasis."""


def detect_contradictions(chunks: list[RetrievedChunk]) -> ContradictionReport:
    if len(chunks) < 2:
        return ContradictionReport()

    # Only check chunks from different documents
    doc_names = {rc.chunk.doc_name for rc in chunks}
    if len(doc_names) < 2:
        return ContradictionReport()

    llm = ChatOllama(
        model=config.OLLAMA_MODEL,
        base_url=config.OLLAMA_BASE_URL,
        temperature=0,
    )

    passages_text = "\n\n---\n\n".join(
        f"Document: {rc.chunk.doc_name} | Page: {rc.chunk.page_number}\n{rc.chunk.text}"
        for rc in chunks[:20]  # cap at 20 passages to avoid context overflow
    )

    try:
        response = llm.invoke([
            SystemMessage(content=_SYSTEM),
            HumanMessage(content=f"Passages to analyze:\n\n{passages_text}"),
        ])
        text = response.content.strip()
        start = text.find("[")
        end = text.rfind("]") + 1
        if start >= 0 and end > start:
            raw = json.loads(text[start:end])
            contradictions = [Contradiction(**item) for item in raw if isinstance(item, dict)]
            return ContradictionReport(
                contradictions=contradictions,
                has_contradictions=len(contradictions) > 0,
            )
    except Exception:
        pass

    return ContradictionReport()
