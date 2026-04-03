"""FastAPI backend — /ingest, /query, /report, /health endpoints."""
from __future__ import annotations
import os
import sys
import uuid
import time
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
import io

from backend.models.schemas import (
    Document, FinalAnswer, QueryRequest, ReportRequest,
    IngestionProgress, ContradictionReport,
)
from backend.ingestion.extractor import extract
from backend.ingestion.chunker import chunk_document
from backend.ingestion.summarizer import summarize_document
from backend.retrieval.embedder import embed_texts, embed_query
from backend.retrieval.vector_store import (
    ensure_collections, upsert_chunks, upsert_doc_summary,
    list_session_docs, delete_session,
)
from backend.retrieval.retriever import retrieve
from backend.reasoning.decomposer import decompose
from backend.reasoning.synthesizer import answer_sub_question, synthesize, _extract_citations
from backend.reasoning.contradiction import detect_contradictions
from backend.reasoning.citation_validator import validate_citations, compute_confidence
from backend.report.generator import generate_report

app = FastAPI(title="DocuMind API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store (replace with Redis for production)
_sessions: dict[str, dict] = {}  # session_id -> {documents, queries}


def _get_session(session_id: str) -> dict:
    if session_id not in _sessions:
        _sessions[session_id] = {"documents": {}, "queries": []}
    return _sessions[session_id]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest")
async def ingest_documents(
    session_id: str = Form(...),
    files: list[UploadFile] = File(...),
):
    """Ingest one or more documents into the session corpus."""
    if len(files) > 20:
        raise HTTPException(400, "Maximum 20 documents per upload")

    session = _get_session(session_id)
    ensure_collections(session_id)

    results: list[IngestionProgress] = []

    for upload in files:
        doc_id = str(uuid.uuid4())
        start = time.time()
        progress = IngestionProgress(
            doc_id=doc_id,
            filename=upload.filename or "unknown",
            status="ingesting",
        )

        try:
            content = await upload.read()
            if len(content) > 50 * 1024 * 1024:
                progress.status = "error"
                progress.error = "File exceeds 50MB limit"
                results.append(progress)
                continue

            # Extract text
            raw_doc = extract(upload.filename or "unknown", content)
            progress.pages_processed = raw_doc.page_count

            # Chunk
            chunks = chunk_document(raw_doc, doc_id, session_id)
            progress.chunks_created = len(chunks)

            # Summarize
            summary = summarize_document(raw_doc.first_1000_tokens_text)

            # Embed chunks
            chunk_texts = [c.text for c in chunks]
            chunk_embeddings = embed_texts(chunk_texts)

            # Store chunks in Qdrant
            chunk_records = []
            for chunk, emb in zip(chunks, chunk_embeddings):
                chunk_records.append({
                    "chunk_id": abs(hash(chunk.chunk_id)) % (2**63),
                    "embedding": emb,
                    "payload": {
                        "chunk_id": chunk.chunk_id,
                        "doc_id": doc_id,
                        "doc_name": upload.filename,
                        "session_id": session_id,
                        "text": chunk.text,
                        "page_number": chunk.page_number,
                        "paragraph_index": chunk.paragraph_index,
                        "section_heading": chunk.section_heading,
                        "token_count": chunk.token_count,
                    },
                })
            upsert_chunks(session_id, chunk_records)

            # Embed and store document summary
            summary_text = f"{summary.title}. {summary.domain}. {' '.join(summary.key_topics)}"
            summary_embedding = embed_query(summary_text)
            upsert_doc_summary(session_id, doc_id, summary_embedding, {
                "doc_id": doc_id,
                "filename": upload.filename,
                "document_type": summary.document_type,
                "domain": summary.domain,
                "key_topics": summary.key_topics,
                "title": summary.title,
            })

            # Build Document record
            doc = Document(
                doc_id=doc_id,
                session_id=session_id,
                filename=upload.filename or "unknown",
                file_type=raw_doc.file_type,
                page_count=raw_doc.page_count,
                chunk_count=len(chunks),
                file_size_bytes=len(content),
                summary=summary,
                status="ready",
            )
            session["documents"][doc_id] = doc

            progress.status = "ready"
            progress.elapsed_seconds = round(time.time() - start, 2)

        except Exception as e:
            progress.status = "error"
            progress.error = str(e)

        results.append(progress)

    return {"results": [r.model_dump() for r in results]}


@app.post("/query")
async def query(req: QueryRequest):
    """Run the full RAG pipeline on a question."""
    session = _get_session(req.session_id)

    query_id = str(uuid.uuid4())

    # Step 1: Decompose question
    sub_questions_text = decompose(req.question)

    # Step 2: Retrieve + answer each sub-question
    all_chunks = []
    sub_question_results = []

    for sq_text in sub_questions_text:
        chunks = retrieve(req.session_id, sq_text, doc_filter=req.doc_filter)
        all_chunks.extend(chunks)
        sq_result = answer_sub_question(sq_text, chunks)
        sub_question_results.append(sq_result)

    # Deduplicate chunks by chunk_id
    seen_ids = set()
    unique_chunks = []
    for rc in all_chunks:
        if rc.chunk.chunk_id not in seen_ids:
            seen_ids.add(rc.chunk.chunk_id)
            unique_chunks.append(rc)

    # Step 3: Synthesize final answer
    final_answer_text = synthesize(req.question, sub_question_results, unique_chunks)

    # Step 4: Contradiction detection
    contradiction_report = detect_contradictions(unique_chunks)

    # Step 5: Citation validation
    verified, unverified = validate_citations(final_answer_text, unique_chunks)
    total_citations = len(verified) + len(unverified)
    confidence = compute_confidence(unique_chunks, verified, total_citations)

    result = FinalAnswer(
        question=req.question,
        answer=final_answer_text,
        citations=verified,
        unverified_citations=unverified,
        sub_questions=sub_question_results,
        contradiction_report=contradiction_report,
        retrieved_chunks=unique_chunks,
        confidence_score=confidence,
        session_id=req.session_id,
        query_id=query_id,
    )

    session["queries"].append(result)
    return result.model_dump()


@app.post("/report")
async def export_report(req: ReportRequest):
    """Generate and return a PDF report for the session."""
    session = _get_session(req.session_id)
    documents = list(session["documents"].values())
    queries = session["queries"]

    if not documents:
        raise HTTPException(400, "No documents in session")

    pdf_bytes = generate_report(documents, queries, corpus_name=req.corpus_name or "Document Corpus")

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="documind_report.pdf"'},
    )


@app.get("/session/{session_id}/documents")
def list_documents(session_id: str):
    session = _get_session(session_id)
    docs = list(session["documents"].values())
    return {"documents": [d.model_dump() for d in docs]}


@app.get("/session/{session_id}/queries")
def list_queries(session_id: str):
    session = _get_session(session_id)
    return {"queries": [q.model_dump() for q in session["queries"]]}


@app.delete("/session/{session_id}")
def clear_session(session_id: str):
    delete_session(session_id)
    if session_id in _sessions:
        del _sessions[session_id]
    return {"status": "cleared"}
