# KG-RAG-QA

# Project demo : https://kg-rag-backend-1qsw.onrender.com

A knowledge-graph-augmented Retrieval-Augmented Generation (RAG) question-answering system.

Pipeline:

```
documents ─▶ ingest & chunk ─▶ entity/relation extraction ─▶ knowledge graph (NetworkX)
                             └▶ TF-IDF vector index over chunks
                                          │
                    question ─▶ hybrid retriever (vector search + graph expansion)
                                          │
                                context assembly ─▶ Claude (LLM) ─▶ answer
```

## Why this design

- **Knowledge graph** (`src/kg_builder.py`): entities and relations extracted from each chunk
  are stored as nodes/edges in a `networkx` graph. This captures structured relationships
  ("Company X acquired Company Y") that pure vector search misses, and lets the retriever
  do multi-hop expansion (find neighbors of matched entities).
- **Vector store** (`src/vector_store.py`): TF-IDF + cosine similarity over chunks. No
  external embedding model download is required (works fully offline), which keeps setup
  simple. Swap in `sentence-transformers` or an API embedding model later if you want denser
  semantic matching — the `VectorStore` interface is small and easy to replace.
- **Hybrid retriever** (`src/retriever.py`): takes top vector hits, pulls in graph neighbors
  of any entities mentioned in the question or in the top hits, and merges/dedupes both into
  one context set. This is the core "GraphRAG"-style trick.
- **QA** (`src/qa.py`): assembles retrieved chunks + relevant graph triples into a prompt and
  calls the Claude API (`ANTHROPIC_API_KEY` env var) to generate a grounded answer with
  citations back to source chunks.

## Setup

```bash
cd kg-rag-qa
pip install -r requirements.txt --break-system-packages
export ANTHROPIC_API_KEY=sk-ant-...   # required only for scripts/ask.py answer generation
```

## Usage

1. Put `.txt` documents in `data/sample_docs/` (a few examples are already there).

2. Build the knowledge graph + vector index:

```bash
python scripts/build_kg.py --docs data/sample_docs --out storage/
```

This writes:
- `storage/graph.gpickle` — the knowledge graph
- `storage/vector_store.pkl` — TF-IDF index + chunk text
- `storage/chunks.json` — raw chunk records (id, text, source, entities)

3. Ask questions:

```bash
python scripts/ask.py --store storage/ --question "How are Acme Corp and Globex related?"
```

Add `--no-llm` to see the retrieved context only, without calling the Claude API (useful for
testing without an API key).

## Project layout

```
src/
  config.py        # constants / tunables
  ingest.py         # load + chunk documents
  entity_extract.py # lightweight NER + relation triples (regex/heuristic, spaCy-optional)
  kg_builder.py      # build & persist the NetworkX knowledge graph
  vector_store.py    # TF-IDF vector index
  retriever.py        # hybrid graph + vector retrieval
  qa.py               # prompt assembly + Claude API call
scripts/
  build_kg.py        # CLI: documents -> graph + index
  ask.py              # CLI: question -> retrieved context -> answer
data/sample_docs/     # example input documents
tests/test_pipeline.py # end-to-end smoke test (no API key needed)
```

## Notes on the entity extractor

`src/entity_extract.py` tries to `import spacy` and use `en_core_web_sm` if it's installed
(better NER + dependency-based subject-verb-object triples). If spaCy/model isn't available,
it falls back to a regex heuristic: capitalized multi-word spans are treated as entities, and
any two entities co-occurring in a sentence are linked with an edge labeled by the connecting
verb phrase (or "related_to" if none is found). This keeps the project runnable with zero
external model downloads; swap in spaCy, a hosted NER API, or an LLM-based extractor for
production-quality graphs.
