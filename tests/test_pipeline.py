"""End-to-end smoke test: ingest -> build graph/index -> retrieve.
Does not call the Claude API (no key required)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.ingest import load_documents
from src.kg_builder import build_graph
from src.vector_store import VectorStore
from src.retriever import retrieve


def test_pipeline():
    docs_dir = os.path.join(os.path.dirname(__file__), "..", "data", "sample_docs")
    chunks = load_documents(docs_dir)
    assert len(chunks) > 0, "expected at least one chunk from sample docs"

    graph = build_graph(chunks)
    assert graph.number_of_nodes() > 0, "expected entities to be extracted into the graph"

    store = VectorStore.build(chunks)

    result = retrieve("How are Acme Corp and Globex Industries related?", graph, store)
    assert len(result.chunks) > 0, "expected at least one retrieved chunk"

    broad_result = retrieve("What is logistic regression?", graph, store)
    assert any("Logistic Regression" == entity or "Logistic Regression" in entity for entity in broad_result.matched_entities), "expected logistic regression to be recognized as the primary entity"
    assert not any(entity == "Machine Learning" for entity in broad_result.matched_entities), "generic chapter headings should not be treated as matched entities"

    print(f"chunks={len(chunks)} nodes={graph.number_of_nodes()} edges={graph.number_of_edges()}")
    print(f"matched_entities={result.matched_entities}")
    print(f"triples={result.triples}")
    print(f"retrieved_chunks={[c.id for c in result.chunks]}")
    print("OK")


if __name__ == "__main__":
    test_pipeline()
