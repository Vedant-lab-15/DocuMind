"""PDF report generation using WeasyPrint + Jinja2."""
from __future__ import annotations
import os
import sys
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from backend.models.schemas import Document, FinalAnswer
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
import config

TEMPLATE_DIR = os.path.dirname(__file__)


def _generate_doc_summary(doc: Document) -> str:
    """Generate a hallucination-controlled paragraph summary for a document."""
    if not doc.summary:
        return f"{doc.filename} — summary not available."

    llm = ChatOllama(
        model=config.OLLAMA_MODEL,
        base_url=config.OLLAMA_BASE_URL,
        temperature=0,
    )

    topics = ", ".join(doc.summary.key_topics[:5]) if doc.summary.key_topics else "general topics"
    prompt = (
        f"Write a single professional paragraph (3-4 sentences) summarizing this document "
        f"based ONLY on the following metadata. Do not invent facts.\n\n"
        f"Filename: {doc.filename}\n"
        f"Type: {doc.summary.document_type}\n"
        f"Domain: {doc.summary.domain}\n"
        f"Key topics: {topics}\n"
        f"Title: {doc.summary.title}"
    )

    try:
        response = llm.invoke([
            SystemMessage(content="You are a professional document analyst writing a report."),
            HumanMessage(content=prompt),
        ])
        return response.content.strip()
    except Exception:
        return f"{doc.filename} covers {topics} in the {doc.summary.domain} domain."


def generate_report(
    documents: list[Document],
    queries: list[FinalAnswer],
    corpus_name: str = "Document Corpus",
) -> bytes:
    """Generate a PDF report and return raw bytes."""
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    template = env.get_template("template.html")

    # Generate per-document summaries
    doc_summaries = {doc.doc_id: _generate_doc_summary(doc) for doc in documents}

    # Build source index grouped by document
    source_index: dict[str, list] = defaultdict(list)
    seen_chunks: set[str] = set()
    for query in queries:
        for rc in query.retrieved_chunks:
            if rc.chunk.chunk_id not in seen_chunks:
                seen_chunks.add(rc.chunk.chunk_id)
                source_index[rc.chunk.doc_name].append(rc.chunk)

    total_chunks = sum(len(v) for v in source_index.values())

    html_content = template.render(
        corpus_name=corpus_name,
        report_date=datetime.utcnow().strftime("%B %d, %Y"),
        documents=documents,
        queries=queries,
        doc_summaries=doc_summaries,
        source_index=dict(source_index),
        total_chunks=total_chunks,
    )

    pdf_bytes = HTML(string=html_content).write_pdf()
    return pdf_bytes
