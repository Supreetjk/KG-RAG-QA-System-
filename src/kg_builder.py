"""Build and persist a NetworkX knowledge graph from document chunks."""

from __future__ import annotations

import pickle
from typing import List

import networkx as nx

from .entity_extract import extract
from .ingest import Chunk


def build_graph(chunks: List[Chunk]) -> nx.MultiDiGraph:
    """Populate a graph where entity nodes are linked by extracted relations,
    and each edge/entity records which chunk(s) it was found in (for citation
    and for graph-based retrieval expansion)."""
    graph = nx.MultiDiGraph()

    for chunk in chunks:
        result = extract(chunk.text)
        chunk.entities = result.entities

        for ent in result.entities:
            if graph.has_node(ent):
                graph.nodes[ent]["chunk_ids"].add(chunk.id)
            else:
                graph.add_node(ent, chunk_ids={chunk.id})

        for subj, rel, obj in result.triples:
            if not graph.has_node(subj):
                graph.add_node(subj, chunk_ids=set())
            if not graph.has_node(obj):
                graph.add_node(obj, chunk_ids=set())
            graph.nodes[subj]["chunk_ids"].add(chunk.id)
            graph.nodes[obj]["chunk_ids"].add(chunk.id)
            graph.add_edge(subj, obj, relation=rel, chunk_id=chunk.id)

    return graph


def save_graph(graph: nx.MultiDiGraph, path: str) -> None:
    with open(path, "wb") as f:
        pickle.dump(graph, f)


def load_graph(path: str) -> nx.MultiDiGraph:
    with open(path, "rb") as f:
        return pickle.load(f)


def neighbors_of(graph: nx.MultiDiGraph, entity: str, hops: int = 1):
    """Return (entity, related_entity, relation, direction) triples within `hops` hops."""
    if entity not in graph:
        return []
    results = []
    frontier = {entity}
    visited = {entity}
    for _ in range(hops):
        next_frontier = set()
        for node in frontier:
            for _, tgt, data in graph.out_edges(node, data=True):
                results.append((node, tgt, data.get("relation", "related_to"), "out"))
                if tgt not in visited:
                    next_frontier.add(tgt)
                    visited.add(tgt)
            for src, _, data in graph.in_edges(node, data=True):
                results.append((src, node, data.get("relation", "related_to"), "in"))
                if src not in visited:
                    next_frontier.add(src)
                    visited.add(src)
        frontier = next_frontier
    return results
