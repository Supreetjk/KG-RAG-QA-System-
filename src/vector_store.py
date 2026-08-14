"""A minimal TF-IDF vector store: no external embedding model download needed.

Swap this out for sentence-transformers, an API embedding model, or FAISS
if you need denser semantic matching at larger scale.
"""

from __future__ import annotations

import pickle
from dataclasses import dataclass
from typing import List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .ingest import Chunk


@dataclass
class VectorStore:
    vectorizer: TfidfVectorizer
    matrix: "any"
    chunks: List[Chunk]

    @classmethod
    def build(cls, chunks: List[Chunk]) -> "VectorStore":
        texts = [c.text for c in chunks]
        vectorizer = TfidfVectorizer(stop_words="english", max_features=20000)
        matrix = vectorizer.fit_transform(texts)
        return cls(vectorizer=vectorizer, matrix=matrix, chunks=chunks)

    def search(self, query: str, top_k: int = 5) -> List[Tuple[Chunk, float]]:
        q_vec = self.vectorizer.transform([query])
        sims = cosine_similarity(q_vec, self.matrix)[0]
        ranked = sorted(range(len(sims)), key=lambda i: sims[i], reverse=True)
        return [(self.chunks[i], float(sims[i])) for i in ranked[:top_k] if sims[i] > 0]

    def save(self, path: str) -> None:
        with open(path, "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load(path: str) -> "VectorStore":
        with open(path, "rb") as f:
            return pickle.load(f)
