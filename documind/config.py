import os

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
OLLAMA_FALLBACK_MODEL = os.getenv("OLLAMA_FALLBACK_MODEL", "mistral")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
QDRANT_COLLECTION_PREFIX = "documind"

CHUNK_MIN_TOKENS = 100
CHUNK_MAX_TOKENS = 512
CHUNK_OVERLAP_TOKENS = 50

LEVEL1_TOP_K_DOCS = 3
LEVEL2_TOP_N_CHUNKS = 5
RERANK_TOP_K = 15

CROSS_ENCODER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

EMBED_DIM = 768  # nomic-embed-text
