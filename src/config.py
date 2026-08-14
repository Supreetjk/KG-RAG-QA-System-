"""Tunable constants for the KG-RAG-QA pipeline."""

# --- chunking ---
CHUNK_SIZE_CHARS = 800
CHUNK_OVERLAP_CHARS = 150

# --- retrieval ---
TOP_K_VECTOR = 5          # top chunks from vector search
GRAPH_HOP_LIMIT = 1        # how many hops to expand from matched entities
MAX_GRAPH_TRIPLES = 15     # cap on graph triples included in context
MAX_CONTEXT_CHUNKS = 8     # cap on total chunks (vector + graph-sourced) sent to the LLM

# --- LLM ---
ANTHROPIC_MODEL = "claude-sonnet-4-6"
GEMINI_MODEL = "gemini-3.6-flash"  # Use basic Gemini Pro model (most compatible)
MAX_ANSWER_TOKENS = 1024

# --- entity extraction fallback heuristic ---
MIN_ENTITY_LEN = 3         # ignore capitalized spans shorter than this
STOPWORDS_LEADING = {"The", "A", "An", "This", "That", "These", "Those"}
