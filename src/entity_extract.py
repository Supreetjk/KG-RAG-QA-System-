"""Extract entities and (subject, relation, object) triples from text.

Tries spaCy (dependency parsing) if the `en_core_web_sm` model is installed;
otherwise falls back to a zero-dependency regex heuristic so the pipeline
always runs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

from . import config

Triple = Tuple[str, str, str]  # (subject, relation, object)

_nlp = None
_SPACY_TRIED = False


def _try_load_spacy():
    global _nlp, _SPACY_TRIED
    if _SPACY_TRIED:
        return _nlp
    _SPACY_TRIED = True
    try:
        import spacy
        _nlp = spacy.load("en_core_web_sm")
    except Exception:
        _nlp = None
    return _nlp


_CAP_SPAN_RE = re.compile(r"\b([A-Z][a-zA-Z0-9&.'-]*(?:\s+[A-Z][a-zA-Z0-9&.'-]*)*)\b")


def _regex_entities(sentence: str) -> List[str]:
    ents = []
    for m in _CAP_SPAN_RE.finditer(sentence):
        span = m.group(1).strip()
        first_word = span.split()[0]
        if first_word in config.STOPWORDS_LEADING:
            span = " ".join(span.split()[1:])
        if len(span) >= config.MIN_ENTITY_LEN and span not in ents:
            ents.append(span)
    return ents


def _regex_triples(sentence: str, entities: List[str]) -> List[Triple]:
    """Naive heuristic: for each adjacent pair of entities in the sentence,
    use the text between them as the relation label."""
    triples: List[Triple] = []
    positions = []
    for ent in entities:
        idx = sentence.find(ent)
        if idx != -1:
            positions.append((idx, ent))
    positions.sort()

    for (idx_a, ent_a), (idx_b, ent_b) in zip(positions, positions[1:]):
        between = sentence[idx_a + len(ent_a): idx_b].strip(" ,.;:")
        # keep the relation label short and verb-like
        words = between.split()
        relation = " ".join(words[:4]) if words else "related_to"
        relation = re.sub(r"[^a-zA-Z0-9\s]", "", relation).strip().lower() or "related_to"
        if ent_a != ent_b:
            triples.append((ent_a, relation, ent_b))
    return triples


def _spacy_triples(doc) -> Tuple[List[str], List[Triple]]:
    entities = [ent.text for ent in doc.ents]
    triples: List[Triple] = []
    for sent in doc.sents:
        subj = None
        verb = None
        obj = None
        for tok in sent:
            if tok.dep_ in ("nsubj", "nsubjpass"):
                subj = tok
            if tok.pos_ == "VERB":
                verb = tok
            if tok.dep_ in ("dobj", "pobj", "attr"):
                obj = tok
        if subj is not None and verb is not None and obj is not None:
            triples.append((subj.text, verb.lemma_, obj.text))
    return entities, triples


@dataclass
class ExtractionResult:
    entities: List[str]
    triples: List[Triple]


def extract(text: str) -> ExtractionResult:
    nlp = _try_load_spacy()
    if nlp is not None:
        doc = nlp(text)
        entities, triples = _spacy_triples(doc)
        # de-dupe while preserving order
        seen = set()
        entities = [e for e in entities if not (e in seen or seen.add(e))]
        return ExtractionResult(entities=entities, triples=triples)

    # --- fallback path ---
    all_entities: List[str] = []
    all_triples: List[Triple] = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if not sentence.strip():
            continue
        ents = _regex_entities(sentence)
        for e in ents:
            if e not in all_entities:
                all_entities.append(e)
        all_triples.extend(_regex_triples(sentence, ents))
    return ExtractionResult(entities=all_entities, triples=all_triples)
