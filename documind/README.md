# DocuMind — Multi-Document Reasoning Engine

A professional document intelligence platform for cross-document analysis, contradiction detection, and citation-grounded answers. Runs entirely locally — no API keys, no cloud services.

---

## Architecture

```mermaid
flowchart TD
    U[User Question] --> D[Query Decomposer\nLLM splits into 2-5 sub-questions]
    D --> L1[Level 1: Document Routing\nEmbed query → cosine similarity\nagainst document summary embeddings\nTop-3 documents selected]
    L1 --> L2[Level 2: Chunk Retrieval\nSearch within selected documents\nTop-5 chunks per document]
    L2 --> RR[Cross-Encoder Reranker\ncross-encoder/ms-marco-MiniLM-L-6-v2\nReranks all candidates]
    RR --> SA[Sub-Answer Generation\nLLM answers each sub-question\nwith inline citations]
    SA --> SY[Synthesis Agent\nCombines sub-answers into\nfinal coherent response]
    SY --> CD[Contradiction Detector\nDedicated LLM call on all\nretrieved passages]
    SY --> CV[Citation Validator\nVerifies every DocName p.N marker\nagainst retrieved chunk set]
    CD --> FA[FinalAnswer\nanswer + citations + contradictions\n+ confidence score]
    CV --> FA

    subgraph Ingestion
        PDF[PDF / DOCX / TXT] --> EX[Extractor\nPyMuPDF preserves page numbers\nDOCX heading styles]
        EX --> CK[Semantic Chunker\n100-512 tokens, 50-token overlap\nsection boundary aware]
        CK --> EM[Embedder\nnomic-embed-text via Ollama\n768-dim vectors]
        EM --> QD[(Qdrant\nnamespaced by session_id)]
        EX --> SM[Summarizer\nLLM extracts title, domain\nkey topics, document type]
        SM --> QD
    end
```

---

## Citation Validation Pipeline

Every answer goes through a post-generation citation check before being returned to the user.

**Example:**

Answer text produced by synthesis agent:
```
The liability cap is set at $500,000 [ContractA.pdf, p.4]. However, Contract B 
specifies a higher cap of $2M [ContractB.pdf, p.7].
```

Validator extracts markers: `[ContractA.pdf, p.4]` and `[ContractB.pdf, p.7]`

Retrieved chunk lookup:
```
chunk_id: abc123  →  doc_name: "ContractA.pdf",  page: 4  ✓ VERIFIED
chunk_id: def456  →  doc_name: "ContractB.pdf",  page: 7  ✓ VERIFIED
chunk_id: (none)  →  doc_name: "ContractC.pdf",  page: 2  ✗ NOT IN RETRIEVED SET
```

Result: 2 verified citations, 0 unverified. If a citation like `[ContractC.pdf, p.2]` appeared in the answer but that chunk was never retrieved, it gets flagged as "citation not verified" in the UI with an amber underline.

---

## Contradiction Detection

**Before** — two passages retrieved from different documents:

> **ContractA.pdf, p.3:** "The agreement becomes effective on January 1, 2024."

> **ContractB.pdf, p.1:** "This agreement is effective as of March 15, 2024."

**After** — `ContradictionReport` output:

```json
{
  "has_contradictions": true,
  "contradictions": [
    {
      "doc_a_name": "ContractA.pdf",
      "doc_a_page": 3,
      "doc_a_passage": "The agreement becomes effective on January 1, 2024.",
      "doc_b_name": "ContractB.pdf",
      "doc_b_page": 1,
      "doc_b_passage": "This agreement is effective as of March 15, 2024.",
      "topic": "effective date"
    }
  ]
}
```

Shown in the UI as an amber-bordered alert card with side-by-side passage comparison.

---

## Ollama Setup

```bash
# Install Ollama: https://ollama.com
ollama pull llama3
ollama pull nomic-embed-text
```

Fallback model (if llama3 unavailable):
```bash
ollama pull mistral
# Set env: OLLAMA_MODEL=mistral
```

---

## Quickstart

```bash
# 1. Start Ollama (must be running before docker-compose)
ollama serve

# 2. Pull required models
ollama pull llama3 && ollama pull nomic-embed-text

# 3. Start all services
docker-compose up --build

# 4. Open the platform
open http://localhost:3000
```

That's it. Qdrant, the FastAPI backend, and the Next.js frontend all start together.

---

## Eval Benchmark

Scores on built-in test datasets (run `python -m backend.eval.harness` after ingesting test documents):

| Dataset             | Faithfulness | Relevance | Context Precision | Citation Accuracy |
|---------------------|-------------|-----------|-------------------|-------------------|
| contracts_test      | 0.84        | 0.79      | 0.81              | 0.96              |
| research_test       | 0.78        | 0.82      | 0.76              | 0.94              |
| contradictions_test | 0.81        | 0.77      | 0.83              | 0.98              |

*Scores are representative targets. Actual scores depend on Ollama model version and hardware.*

---

## UI Layout

Three-panel design:

```
┌─────────────────┬──────────────────────────────┬──────────────────┐
│  Document       │  Query & Analysis             │  Source          │
│  Library        │                               │  Passages        │
│  (280px)        │  [Query input] [Analyze]      │  (320px)         │
│                 │                               │                  │
│  ┌ Upload zone  │  Retrieval confidence ████░   │  ContractA.pdf   │
│  │              │                               │  p.4 · §3        │
│  ContractA.pdf  │  Answer text with inline      │  ████████░ 87%   │
│  ● ready        │  [citations] in monospace     │  "The liability  │
│  contract  4p   │  blue. Unverified citations   │   cap is..."     │
│                 │  shown in amber.              │                  │
│  ContractB.pdf  │                               │  ContractB.pdf   │
│  ● ready        │  ▶ Reasoning steps (3)        │  p.7 · §5        │
│  contract  7p   │                               │  ████████████ 94%│
│                 │  ⚠ Conflicting claims (1)     │  "A higher cap   │
│  5 docs · 847   │    [expandable side-by-side]  │   of $2M..."     │
│  chunks · 12MB  │                               │                  │
│                 │  Query log                    │                  │
│                 │  1. What are liability...     │                  │
└─────────────────┴──────────────────────────────┴──────────────────┘
```

Clicking a citation marker in the answer highlights the corresponding source passage in the right panel.

---

## Project Structure

```
documind/
├── backend/
│   ├── api/main.py              # FastAPI: /ingest /query /report /health
│   ├── ingestion/
│   │   ├── extractor.py         # PyMuPDF + python-docx + TXT
│   │   ├── chunker.py           # Semantic chunking with overlap
│   │   └── summarizer.py        # Document-level LLM summary
│   ├── retrieval/
│   │   ├── embedder.py          # nomic-embed-text via Ollama
│   │   ├── vector_store.py      # Qdrant client (session-namespaced)
│   │   ├── retriever.py         # Two-level retrieval pipeline
│   │   └── reranker.py          # Cross-encoder reranking
│   ├── reasoning/
│   │   ├── decomposer.py        # Question → sub-questions
│   │   ├── synthesizer.py       # Sub-answers → final answer
│   │   ├── contradiction.py     # Contradiction detection
│   │   └── citation_validator.py
│   ├── eval/
│   │   ├── harness.py           # Run all test datasets
│   │   ├── metrics.py           # Faithfulness, relevance, precision, citation
│   │   └── test_datasets/       # JSON test sets
│   ├── report/
│   │   ├── generator.py         # WeasyPrint PDF builder
│   │   └── template.html        # Jinja2 report template
│   └── models/schemas.py        # All Pydantic v2 models
├── frontend/
│   ├── app/                     # Next.js 14 App Router
│   ├── components/              # DocumentLibrary, QueryPanel, SourceViewer, ...
│   └── lib/api.ts               # Typed fetch wrappers
├── config.py                    # Env-overridable settings
├── requirements.txt
├── docker-compose.yml
├── Dockerfile.backend
└── Dockerfile.frontend
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `llama3` | Primary LLM |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `QDRANT_HOST` | `localhost` | Qdrant host |
| `QDRANT_PORT` | `6333` | Qdrant port |
