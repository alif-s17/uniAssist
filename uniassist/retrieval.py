"""Hybrid retrieval: BM25 (always) + dense embeddings (optional), fused with
Reciprocal Rank Fusion. RRF is for ranking only; confidence should use raw scores."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Protocol, Sequence

import numpy as np
from rank_bm25 import BM25Okapi

STOPWORDS = frozenset(
    "a an the of in on at to for from by with and or is are was were be been it its this that these those "
    "what which who whom when where how do does did can could should would i me my we our you your "
    "about tell please".split()
)
_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def tokenize(text: str) -> List[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


class Embedder(Protocol):
    def encode_docs(self, texts: Sequence[str]) -> np.ndarray: ...
    def encode_query(self, text: str) -> np.ndarray: ...


class SentenceEmbedder:
    """Thin wrapper around sentence-transformers (imported lazily; it is optional)."""

    def __init__(self, model_name: str, device: str = "cpu"):
        from sentence_transformers import SentenceTransformer  # optional dependency

        self.model = SentenceTransformer(model_name, device=device)
        self.is_e5 = "e5" in model_name.lower()

    def encode_docs(self, texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
        texts = [f"passage: {t}" for t in texts] if self.is_e5 else list(texts)
        return self.model.encode(
            texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=True
        ).astype("float32")

    def encode_query(self, text: str) -> np.ndarray:
        text = f"query: {text}" if self.is_e5 else text
        return self.model.encode([text], normalize_embeddings=True).astype("float32")[0]


@dataclass
class Hit:
    idx: int
    score: float  # fused ranking score (RRF) - do not use for confidence gating
    text: str
    bm25: float = 0.0
    cosine: float | None = None


def rrf(rankings: Sequence[Sequence[int]], weights: Sequence[float], k: int = 60) -> List[tuple]:
    """Reciprocal Rank Fusion: score(d) = sum_i w_i / (k + rank_i(d))."""
    scores: dict = {}
    for w, ranking in zip(weights, rankings):
        for rank, idx in enumerate(ranking):
            scores[idx] = scores.get(idx, 0.0) + w / (k + rank + 1)
    return sorted(scores.items(), key=lambda kv: -kv[1])


class Retriever:
    def __init__(
        self,
        chunks: List[str],
        embeddings: Optional[np.ndarray] = None,
        embedder: Optional[Embedder] = None,
        min_dense_score: float = 0.30,
        pool: int = 20,
    ):
        self.chunks = chunks
        self.bm25 = BM25Okapi([tokenize(c) or ["_"] for c in chunks])
        self.embeddings = embeddings
        self.embedder = embedder
        self.min_dense_score = min_dense_score
        self.pool = pool

    @property
    def dense_enabled(self) -> bool:
        return self.embeddings is not None and self.embedder is not None

    def search(self, query: str, k: int = 4) -> List[Hit]:
        rankings, weights = [], []
        bm = None
        sims = None

        q_tokens = tokenize(query)
        if q_tokens:
            bm = self.bm25.get_scores(q_tokens)
            order = np.argsort(-bm)[: self.pool]
            lex = [int(i) for i in order if bm[i] > 0]
            if lex:
                rankings.append(lex)
                weights.append(1.0)

        if self.dense_enabled:
            qv = self.embedder.encode_query(query)
            sims = self.embeddings @ qv
            order = np.argsort(-sims)[: self.pool]
            dense = [int(i) for i in order if sims[i] >= self.min_dense_score]
            if dense:
                rankings.append(dense)
                weights.append(1.0)

        fused = rrf(rankings, weights)[:k]
        hits = []
        for i, s in fused:
            bm25_score = float(bm[i]) if bm is not None else 0.0
            cosine = float(sims[i]) if sims is not None else None
            hits.append(Hit(idx=int(i), score=float(s), text=self.chunks[i], bm25=bm25_score, cosine=cosine))
        return hits
