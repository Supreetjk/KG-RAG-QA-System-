"""Hybrid retrieval: TF-IDF vector search + knowledge-graph neighbor expansion."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple

import networkx as nx

from . import config
from .entity_extract import extract
from .ingest import Chunk
from .kg_builder import neighbors_of
from .vector_store import VectorStore


@dataclass
class RetrievalResult:
    chunks: List[Chunk] = field(default_factory=list)
    triples: List[Tuple[str, str, str]] = field(default_factory=list)  # (subj, relation, obj)
    matched_entities: List[str] = field(default_factory=list)


def _normalize_entity_name(name: str) -> str:
    return " ".join(name.strip().split())


def _entities_in_question(question: str, graph: nx.MultiDiGraph) -> List[str]:
    """Extract entities from the question and keep only ones that exist in the graph
    (exact match, then loose substring match as a fallback)."""
    q_lower = question.lower()
    found = [
        _normalize_entity_name(e)
        for e in extract(question).entities
        if _normalize_entity_name(e) in graph
    ]
    if found:
        return found

    # loose fallback: check if any graph node name appears in the question text
    candidates = []
    for n in graph.nodes:
        if len(n) <= 2:
            continue
        if n.lower() in q_lower:
            candidates.append(n)
    return candidates


def _is_question_noise(entity: str, question: str) -> bool:
    text = question.lower()
    entity_lower = entity.lower()
    if entity_lower in {"machine learning", "deep learning", "table of contents", "prepared for students", "evaluation metrics"}:
        return True
    if len(entity) <= 3:
        return True
    return entity_lower in text or entity_lower.replace("-", " ") in text or entity_lower.startswith("chapter")


def retrieve(question: str, graph: nx.MultiDiGraph, store: VectorStore) -> RetrievalResult:
    result = RetrievalResult()

    # 1. Vector search over chunks
    vector_hits = store.search(question, top_k=config.TOP_K_VECTOR)
    chunk_by_id = {c.id: c for c in store.chunks}
    seen_chunk_ids = set()
    for chunk, _score in vector_hits:
        if chunk.id not in seen_chunk_ids:
            result.chunks.append(chunk)
            seen_chunk_ids.add(chunk.id)

    # 2. Entities mentioned in the question (plus only the relevant entities from top vector hits)
    entities = set(_entities_in_question(question, graph))
    for chunk, _ in vector_hits[:2]:
        relevant = [
            e for e in chunk.entities
            if e in graph and not _is_question_noise(e, question)
        ]
        entities.update(relevant)

    # Keep only entities that are either directly in the question or strongly connected to it.
    question_entities = [e for e in sorted(entities) if not _is_question_noise(e, question)]
    if question_entities:
        result.matched_entities = question_entities
    else:
        result.matched_entities = sorted(entities)

    # 3. Graph expansion from matched entities
    seen_triples = set()
    for ent in result.matched_entities:
        for subj, obj, relation, _direction in neighbors_of(graph, ent, hops=config.GRAPH_HOP_LIMIT):
            key = (subj, relation, obj)
            if key not in seen_triples:
                seen_triples.add(key)
                result.triples.append(key)
            if len(result.triples) >= config.MAX_GRAPH_TRIPLES:
                break
        if len(result.triples) >= config.MAX_GRAPH_TRIPLES:
            break

    # 4. Pull in chunks referenced by graph edges (grounds the triples in text)
    for subj, obj in [(t[0], t[2]) for t in result.triples]:
        for node in (subj, obj):
            if node in graph:
                for cid in graph.nodes[node].get("chunk_ids", []):
                    if cid not in seen_chunk_ids and cid in chunk_by_id:
                        if len(result.chunks) >= config.MAX_CONTEXT_CHUNKS:
                            break
                        result.chunks.append(chunk_by_id[cid])
                        seen_chunk_ids.add(cid)

    result.chunks = result.chunks[: config.MAX_CONTEXT_CHUNKS]
    return result
