"""
Semantic drift tracking: embed each result's output with sentence-transformers
and compare (cosine similarity) against the same test case's output in the
run's designated baseline. A low similarity means the agent's behavior
changed even if the judge's numeric score didn't move much.
"""
from functools import lru_cache

import numpy as np

from app.config import get_settings

settings = get_settings()


@lru_cache(maxsize=1)
def _model():
    # Imported lazily so the API can boot without the (fairly heavy) model
    # loaded until an embedding is actually requested.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model)


def embed(text: str) -> list[float]:
    if not text:
        return []
    vec = _model().encode(text, normalize_embeddings=True)
    return vec.tolist()


def cosine_similarity(a: list[float], b: list[float]) -> float | None:
    if not a or not b:
        return None
    va, vb = np.array(a), np.array(b)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    if denom == 0:
        return None
    return float(np.dot(va, vb) / denom)


def is_drifted(similarity: float | None) -> bool | None:
    if similarity is None:
        return None
    return similarity < settings.drift_similarity_threshold
