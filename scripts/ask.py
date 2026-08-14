#!/usr/bin/env python3
"""Ask a question against a previously built graph + vector store.

Usage:
    python scripts/ask.py --store storage/ --question "How are Acme and Globex related?"
    python scripts/ask.py --store storage/ --question "..." --no-llm   # inspect context only
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.kg_builder import load_graph
from src.vector_store import VectorStore
from src.retriever import retrieve
from src.qa import answer, format_context


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", required=True, help="Directory containing graph/index files")
    parser.add_argument("--question", required=True)
    parser.add_argument("--no-llm", action="store_true", help="Skip the Claude API call; print retrieved context only")
    args = parser.parse_args()

    graph = load_graph(os.path.join(args.store, "graph.gpickle"))
    store = VectorStore.load(os.path.join(args.store, "vector_store.pkl"))

    result = retrieve(args.question, graph, store)

    print("=" * 70)
    print(f"Matched entities: {result.matched_entities}")
    print(f"Graph triples used: {len(result.triples)}")
    print(f"Chunks used: {len(result.chunks)}")
    print("=" * 70)

    if args.no_llm:
        print(format_context(result))
        return

    try:
        response = answer(args.question, result)
        print("\nANSWER:\n")
        print(response)
    except RuntimeError as e:
        print(f"\n[!] {e}")
        print("\nRetrieved context (for inspection):\n")
        print(format_context(result))


if __name__ == "__main__":
    main()
