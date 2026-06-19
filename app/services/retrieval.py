"""Incident retrieval via lightweight lexical similarity.

Given a free-text incident description, returns the most similar historical
incidents stored in SQLite. Similarity is TF-IDF cosine over the incident
descriptions, computed in pure Python (no external dependencies).

This is intentionally simple and fully explainable. It can be swapped for
embedding-based retrieval (e.g. sentence-transformers + a vector store) later
without changing the public `retrieve_similar` signature.
"""

import math
import re
import sqlite3
from collections import Counter
from pathlib import Path

from app.db.database import get_connection
from app.db.init_db import DEFAULT_DB_PATH

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    """Lowercase and split text into alphanumeric word tokens."""
    return _TOKEN_RE.findall(text.lower())


def _tf(tokens: list[str]) -> dict[str, float]:
    """Term frequency, normalized by document length."""
    counts = Counter(tokens)
    total = len(tokens)
    return {term: count / total for term, count in counts.items()}


def _idf(documents: list[list[str]]) -> dict[str, float]:
    """Inverse document frequency over a tokenized corpus (smoothed)."""
    n_docs = len(documents)
    df: Counter[str] = Counter()
    for tokens in documents:
        for term in set(tokens):
            df[term] += 1
    # Smoothed idf keeps weights positive even for terms in every document.
    return {term: math.log((1 + n_docs) / (1 + freq)) + 1 for term, freq in df.items()}


def _tfidf_vector(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    """Build a sparse TF-IDF vector for one document's tokens."""
    return {term: tf * idf.get(term, 0.0) for term, tf in _tf(tokens).items()}


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    """Cosine similarity between two sparse vectors."""
    # Iterate over the smaller vector for the dot product.
    if len(a) > len(b):
        a, b = b, a
    dot = sum(weight * b.get(term, 0.0) for term, weight in a.items())
    norm_a = math.sqrt(sum(w * w for w in a.values()))
    norm_b = math.sqrt(sum(w * w for w in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def retrieve_similar(
    query: str,
    top_k: int = 3,
    db_path: Path = DEFAULT_DB_PATH,
    conn: sqlite3.Connection | None = None,
) -> list[dict]:
    """Return the `top_k` incidents most similar to `query`.

    Each result is the incident row as a dict plus a `score` field (cosine
    similarity in [0, 1]). Results are sorted by descending score; incidents
    with zero similarity are omitted.
    """
    owns_conn = conn is None
    if owns_conn:
        conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT id, machine_id, description, resolution FROM incidents"
        ).fetchall()
    finally:
        if owns_conn:
            conn.close()

    if not rows:
        return []

    incidents = [dict(row) for row in rows]
    corpus_tokens = [_tokenize(inc["description"]) for inc in incidents]

    idf = _idf(corpus_tokens)
    query_vec = _tfidf_vector(_tokenize(query), idf)

    scored = []
    for inc, tokens in zip(incidents, corpus_tokens):
        score = _cosine(query_vec, _tfidf_vector(tokens, idf))
        if score > 0:
            scored.append({**inc, "score": round(score, 4)})

    scored.sort(key=lambda inc: inc["score"], reverse=True)
    return scored[:top_k]
