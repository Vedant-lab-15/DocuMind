from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime


class DocumentSummary(BaseModel):
    title: str
    domain: str
    key_topics: list[str]
    document_type: str  # contract / report / research / manual / other


class Document(BaseModel):
    doc_id: str
    session_id: str
    filename: str
    file_type: str  # pdf / docx / txt
    page_count: int
    chunk_count: int
    file_size_bytes: int
    summary: Optional[DocumentSummary] = None
    summary_embedding: Optional[list[float]] = None
    ingested_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "pending"  # pending / ingesting / ready / error


class Chunk(BaseModel):
    chunk_id: str
    doc_id: str
    doc_name: str
    session_id: str
    text: str
    page_number: int
    paragraph_index: int
    section_heading: Optional[str] = None
    token_count: int
    embedding: Optional[list[float]] = None


class CitationMarker(BaseModel):
    doc_name: str
    page_number: int
    chunk_id: str
    verified: bool = False


class SubQuestion(BaseModel):
    question: str
    answer: str
    citations: list[CitationMarker] = []
    retrieved_chunk_ids: list[str] = []


class Contradiction(BaseModel):
    doc_a_name: str
    doc_a_page: int
    doc_a_passage: str
    doc_b_name: str
    doc_b_page: int
    doc_b_passage: str
    topic: str


class ContradictionReport(BaseModel):
    contradictions: list[Contradiction] = []
    has_contradictions: bool = False


class RetrievedChunk(BaseModel):
    chunk: Chunk
    relevance_score: float
    rerank_score: Optional[float] = None


class FinalAnswer(BaseModel):
    question: str
    answer: str
    citations: list[CitationMarker] = []
    unverified_citations: list[CitationMarker] = []
    sub_questions: list[SubQuestion] = []
    contradiction_report: ContradictionReport = Field(default_factory=ContradictionReport)
    retrieved_chunks: list[RetrievedChunk] = []
    confidence_score: float = 0.0
    session_id: str
    query_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EvalResult(BaseModel):
    dataset_name: str
    answer_faithfulness: float
    answer_relevance: float
    context_precision: float
    citation_accuracy: float
    num_questions: int
    details: list[dict] = []


class IngestRequest(BaseModel):
    session_id: str


class QueryRequest(BaseModel):
    session_id: str
    question: str
    doc_filter: Optional[list[str]] = None  # list of doc_ids to restrict scope


class ReportRequest(BaseModel):
    session_id: str
    corpus_name: Optional[str] = "Document Corpus"


class IngestionProgress(BaseModel):
    doc_id: str
    filename: str
    status: str
    pages_processed: int = 0
    chunks_created: int = 0
    elapsed_seconds: float = 0.0
    error: Optional[str] = None
