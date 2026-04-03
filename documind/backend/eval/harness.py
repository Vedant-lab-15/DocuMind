"""Evaluation harness — runs all test datasets and outputs scores."""
from __future__ import annotations
import json
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from backend.eval.metrics import (
    answer_faithfulness, answer_relevance, context_precision, citation_accuracy
)
from backend.models.schemas import EvalResult

DATASETS_DIR = os.path.join(os.path.dirname(__file__), "test_datasets")


def run_dataset(dataset_name: str, pipeline_fn) -> EvalResult:
    """
    pipeline_fn: callable(question: str, session_id: str) -> FinalAnswer
    """
    dataset_path = os.path.join(DATASETS_DIR, f"{dataset_name}.json")
    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    with open(dataset_path) as f:
        dataset = json.load(f)

    session_id = f"eval_{dataset_name}"
    details = []
    faithfulness_scores = []
    relevance_scores = []
    precision_scores = []
    citation_scores = []

    for item in dataset["questions"]:
        question = item["question"]
        try:
            result = pipeline_fn(question, session_id)
            passages = [rc.chunk.text for rc in result.retrieved_chunks]
            chunk_id_map = {
                f"{rc.chunk.doc_name}::{rc.chunk.page_number}": rc.chunk.chunk_id
                for rc in result.retrieved_chunks
            }
            retrieved_ids = [rc.chunk.chunk_id for rc in result.retrieved_chunks]

            f_score = answer_faithfulness(result.answer, passages)
            r_score = answer_relevance(question, result.answer)
            p_score = context_precision(question, passages)
            c_score = citation_accuracy(result.answer, retrieved_ids, chunk_id_map)

            faithfulness_scores.append(f_score)
            relevance_scores.append(r_score)
            precision_scores.append(p_score)
            citation_scores.append(c_score)

            details.append({
                "question": question,
                "faithfulness": f_score,
                "relevance": r_score,
                "context_precision": p_score,
                "citation_accuracy": c_score,
            })
        except Exception as e:
            details.append({"question": question, "error": str(e)})

    def avg(lst): return round(sum(lst) / len(lst), 3) if lst else 0.0

    return EvalResult(
        dataset_name=dataset_name,
        answer_faithfulness=avg(faithfulness_scores),
        answer_relevance=avg(relevance_scores),
        context_precision=avg(precision_scores),
        citation_accuracy=avg(citation_scores),
        num_questions=len(dataset["questions"]),
        details=details,
    )


def run_all(pipeline_fn) -> list[EvalResult]:
    datasets = ["contracts_test", "research_test", "contradictions_test"]
    results = []
    for ds in datasets:
        try:
            result = run_dataset(ds, pipeline_fn)
            results.append(result)
            print(f"\n=== {ds} ===")
            print(f"  Faithfulness:      {result.answer_faithfulness:.3f}")
            print(f"  Relevance:         {result.answer_relevance:.3f}")
            print(f"  Context Precision: {result.context_precision:.3f}")
            print(f"  Citation Accuracy: {result.citation_accuracy:.3f}")
        except FileNotFoundError as e:
            print(f"Skipping {ds}: {e}")
    return results


if __name__ == "__main__":
    # Example: run with a mock pipeline
    def mock_pipeline(question, session_id):
        from backend.models.schemas import FinalAnswer
        import uuid
        return FinalAnswer(
            question=question,
            answer="No pipeline configured.",
            session_id=session_id,
            query_id=str(uuid.uuid4()),
        )
    run_all(mock_pipeline)
