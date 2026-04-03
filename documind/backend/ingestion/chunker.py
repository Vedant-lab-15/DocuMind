"""Semantic chunking: split on section boundaries, then by paragraph with overlap."""
from __future__ import annotations
import re
import uuid
from typing import Optional
from backend.ingestion.extractor import RawDocument, RawPage
from backend.models.schemas import Chunk

# Approximate token count: 1 token ≈ 4 chars
def _token_count(text: str) -> int:
    return max(1, len(text) // 4)


def _split_into_paragraphs(text: str) -> list[str]:
    paras = re.split(r"\n{2,}|\r\n{2,}", text)
    return [p.strip() for p in paras if p.strip()]


def _merge_short_paragraphs(paras: list[str], min_tokens: int) -> list[str]:
    """Merge consecutive short paragraphs until they meet min_tokens."""
    merged: list[str] = []
    buffer = ""
    for para in paras:
        if buffer:
            candidate = buffer + "\n\n" + para
            if _token_count(candidate) < min_tokens:
                buffer = candidate
                continue
            else:
                merged.append(buffer)
                buffer = para
        else:
            buffer = para
    if buffer:
        merged.append(buffer)
    return merged


def _split_oversized(text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
    """Split a text block that exceeds max_tokens, with overlap."""
    words = text.split()
    chars_per_token = 4
    max_chars = max_tokens * chars_per_token
    overlap_chars = overlap_tokens * chars_per_token

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + max_chars
        chunk = text[start:end]
        chunks.append(chunk.strip())
        if end >= len(text):
            break
        start = end - overlap_chars

    return [c for c in chunks if c]


def chunk_document(
    raw_doc: RawDocument,
    doc_id: str,
    session_id: str,
    min_tokens: int = 100,
    max_tokens: int = 512,
    overlap_tokens: int = 50,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    para_index = 0

    for page in raw_doc.pages:
        paragraphs = _split_into_paragraphs(page.text)
        paragraphs = _merge_short_paragraphs(paragraphs, min_tokens)

        for para in paragraphs:
            tc = _token_count(para)
            if tc > max_tokens:
                sub_chunks = _split_oversized(para, max_tokens, overlap_tokens)
            else:
                sub_chunks = [para]

            for sub in sub_chunks:
                if _token_count(sub) < min_tokens // 2:
                    continue  # skip tiny fragments
                chunks.append(Chunk(
                    chunk_id=str(uuid.uuid4()),
                    doc_id=doc_id,
                    doc_name=raw_doc.filename,
                    session_id=session_id,
                    text=sub,
                    page_number=page.page_number,
                    paragraph_index=para_index,
                    section_heading=page.section_heading,
                    token_count=_token_count(sub),
                ))
                para_index += 1

    return chunks
