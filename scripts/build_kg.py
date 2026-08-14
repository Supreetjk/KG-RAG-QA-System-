#!/usr/bin/env python3
"""Build the knowledge graph + vector index from a directory of .txt documents.

Usage:
    python scripts/build_kg.py --docs data/sample_docs --out storage/
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.ingest import load_documents
from src.kg_builder import build_graph, save_graph
from src.vector_store import VectorStore


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", required=True, help="Directory of .txt documents")
    parser.add_argument("--out", required=True, help="Output directory for graph/index")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)

    print(f"Loading and chunking documents from {args.docs} ...")
    chunks = load_documents(args.docs)
    print(f"  {len(chunks)} chunks created")

    print("Extracting entities/relations and building knowledge graph ...")
    graph = build_graph(chunks)  # also populates chunk.entities in place
    print(f"  graph: {graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges")

    print("Building TF-IDF vector index ...")
    store = VectorStore.build(chunks)

    graph_path = os.path.join(args.out, "graph.gpickle")
    store_path = os.path.join(args.out, "vector_store.pkl")
    chunks_path = os.path.join(args.out, "chunks.json")

    save_graph(graph, graph_path)
    store.save(store_path)
    with open(chunks_path, "w", encoding="utf-8") as f:
        json.dump(
            [{"id": c.id, "source": c.source, "entities": c.entities, "text": c.text} for c in chunks],
            f,
            indent=2,
        )

    print(f"Saved graph -> {graph_path}")
    print(f"Saved vector store -> {store_path}")
    print(f"Saved chunk records -> {chunks_path}")


if __name__ == "__main__":
    main()
