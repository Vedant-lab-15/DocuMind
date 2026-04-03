"""Decompose a complex question into 2-5 atomic sub-questions."""
from __future__ import annotations
import json
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
import config

_SYSTEM = """You are a research analyst. Break down the user's question into 2-5 atomic 
sub-questions that together fully answer the original question. Each sub-question should 
be independently answerable from document passages.

Respond ONLY with a JSON array of strings:
["sub-question 1", "sub-question 2", ...]

Rules:
- 2 sub-questions minimum, 5 maximum
- Each sub-question must be specific and self-contained
- Do not include the original question as a sub-question
- Focus on factual, retrievable information"""


def decompose(question: str) -> list[str]:
    llm = ChatOllama(
        model=config.OLLAMA_MODEL,
        base_url=config.OLLAMA_BASE_URL,
        temperature=0,
    )

    try:
        response = llm.invoke([
            SystemMessage(content=_SYSTEM),
            HumanMessage(content=f"Question: {question}"),
        ])
        text = response.content.strip()
        start = text.find("[")
        end = text.rfind("]") + 1
        if start >= 0 and end > start:
            sub_questions = json.loads(text[start:end])
            if isinstance(sub_questions, list) and sub_questions:
                return [str(q) for q in sub_questions[:5]]
    except Exception:
        pass

    # Fallback: return original question as single sub-question
    return [question]
