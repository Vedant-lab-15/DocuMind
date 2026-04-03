"""Answer sub-questions and synthesize a final cited answer."""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from backend.models.schemas import SubQuestion, RetrievedChunk, CitationMarker
import config

_SUB_ANSWER_SYSTEM = """You are a document analyst. Answer the question using ONLY the 
provided source passages. Every factual claim must end with a citation in the format 
[DocName, p.N] where DocName is the exact document name and N is the page number.

If the passages do not contain enough information, say "Insufficient information in 
provided passages."

Source passages:
{passages}"""

_SYNTHESIS_SYSTEM = """You are a senior research analyst synthesizing findings from 
multiple document analyses. Combine the sub-answers into a single coherent response.

Rules:
- Preserve all citation markers [DocName, p.N] from sub-answers
- Do not add new citations not present in sub-answers
- Write in professional, analytical prose
- If sub-answers conflict, note the discrepancy explicitly
- Every factual sentence must have a citation marker"""


def _format_passages(chunks: list[RetrievedChunk]) -> str:
    parts = []
    for rc in chunks:
        c = rc.chunk
        heading = f" | {c.section_heading}" if c.section_heading else ""
        parts.append(
            f"[{c.doc_name}, p.{c.page_number}{heading}]\n{c.text}"
        )
    return "\n\n---\n\n".join(parts)


def answer_sub_question(
    question: str,
    chunks: list[RetrievedChunk],
) -> SubQuestion:
    llm = ChatOllama(
        model=config.OLLAMA_MODEL,
        base_url=config.OLLAMA_BASE_URL,
        temperature=0.1,
    )

    passages = _format_passages(chunks)
    system = _SUB_ANSWER_SYSTEM.format(passages=passages)

    try:
        response = llm.invoke([
            SystemMessage(content=system),
            HumanMessage(content=f"Question: {question}"),
        ])
        answer_text = response.content.strip()
    except Exception as e:
        answer_text = f"Error generating answer: {e}"

    citations = _extract_citations(answer_text, chunks)
    chunk_ids = [rc.chunk.chunk_id for rc in chunks]

    return SubQuestion(
        question=question,
        answer=answer_text,
        citations=citations,
        retrieved_chunk_ids=chunk_ids,
    )


def synthesize(
    original_question: str,
    sub_questions: list[SubQuestion],
    all_chunks: list[RetrievedChunk],
) -> str:
    if len(sub_questions) == 1:
        return sub_questions[0].answer

    llm = ChatOllama(
        model=config.OLLAMA_MODEL,
        base_url=config.OLLAMA_BASE_URL,
        temperature=0.1,
    )

    sub_answers_text = "\n\n".join(
        f"Sub-question {i+1}: {sq.question}\nFindings: {sq.answer}"
        for i, sq in enumerate(sub_questions)
    )

    try:
        response = llm.invoke([
            SystemMessage(content=_SYNTHESIS_SYSTEM),
            HumanMessage(content=(
                f"Original question: {original_question}\n\n"
                f"Sub-question findings:\n{sub_answers_text}\n\n"
                "Synthesize a comprehensive final answer:"
            )),
        ])
        return response.content.strip()
    except Exception as e:
        # Fallback: concatenate sub-answers
        return "\n\n".join(sq.answer for sq in sub_questions)


def _extract_citations(text: str, chunks: list[RetrievedChunk]) -> list[CitationMarker]:
    """Extract [DocName, p.N] markers from text and match to retrieved chunks."""
    import re
    pattern = r'\[([^\]]+),\s*p\.(\d+)\]'
    matches = re.findall(pattern, text)

    citations = []
    seen = set()
    for doc_name, page_str in matches:
        key = (doc_name.strip(), int(page_str))
        if key in seen:
            continue
        seen.add(key)

        # Try to find matching chunk
        matched_chunk_id = ""
        for rc in chunks:
            if (rc.chunk.doc_name == doc_name.strip() and
                    rc.chunk.page_number == int(page_str)):
                matched_chunk_id = rc.chunk.chunk_id
                break

        citations.append(CitationMarker(
            doc_name=doc_name.strip(),
            page_number=int(page_str),
            chunk_id=matched_chunk_id,
            verified=bool(matched_chunk_id),
        ))

    return citations
