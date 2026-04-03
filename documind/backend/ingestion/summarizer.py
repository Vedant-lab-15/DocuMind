"""Generate document-level summaries using the local LLM."""
from __future__ import annotations
import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from backend.models.schemas import DocumentSummary
import config


_SYSTEM = """You are a document analysis assistant. Given the beginning of a document, 
extract structured metadata. Respond ONLY with valid JSON matching this schema:
{
  "title": "string",
  "domain": "string (e.g. legal, finance, medical, technical, general)",
  "key_topics": ["topic1", "topic2", ...],
  "document_type": "contract|report|research|manual|other"
}"""


def summarize_document(first_1000_tokens_text: str) -> DocumentSummary:
    llm = ChatOllama(
        model=config.OLLAMA_MODEL,
        base_url=config.OLLAMA_BASE_URL,
        temperature=0,
    )

    prompt = f"Document excerpt:\n\n{first_1000_tokens_text[:4000]}\n\nExtract the metadata JSON:"

    try:
        response = llm.invoke([
            SystemMessage(content=_SYSTEM),
            HumanMessage(content=prompt),
        ])
        text = response.content.strip()
        # Extract JSON from response
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(text[start:end])
            return DocumentSummary(**data)
    except Exception:
        pass

    # Fallback
    return DocumentSummary(
        title="Unknown Document",
        domain="general",
        key_topics=[],
        document_type="other",
    )
