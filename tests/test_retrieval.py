import zlib

import numpy as np

from uniassist.retrieval import Retriever, rrf, tokenize

CHUNKS = [
    "The library is open from 8 AM to 8 PM.",
    "Tuition fee is Tk. 4,500 per credit.",
    "Scholarship waiver of 50% for GPA 3.90.",
]


class FakeEmbedder:
    """Deterministic bag-of-words hashing embedder, so tests need no model download."""

    dim = 64

    def _vec(self, text):
        v = np.zeros(self.dim, dtype="float32")
        for t in tokenize(text):
            v[zlib.crc32(t.encode()) % self.dim] += 1.0
        n = np.linalg.norm(v)
        return v / n if n else v

    def encode_docs(self, texts):
        return np.stack([self._vec(t) for t in texts])

    def encode_query(self, text):
        return self._vec(text)


def test_tokenize_drops_stopwords():
    assert tokenize("What is the tuition fee?") == ["tuition", "fee"]


def test_bm25_ranks_relevant_chunk_first():
    r = Retriever(CHUNKS)
    assert r.search("tuition fee per credit", k=2)[0].idx == 1


def test_no_overlap_returns_nothing():
    assert Retriever(CHUNKS).search("quantum chromodynamics") == []
    assert Retriever(CHUNKS).search("what is the") == []  # only stopwords


def test_rrf_prefers_docs_ranked_high_in_both_lists():
    fused = rrf([[1, 2, 3], [3, 1, 2]], [1.0, 1.0])
    assert fused[0][0] == 1


def test_hybrid_with_dense_embeddings():
    emb = FakeEmbedder()
    r = Retriever(CHUNKS, emb.encode_docs(CHUNKS), emb, min_dense_score=0.1)
    assert r.dense_enabled
    assert r.search("library hours", k=1)[0].idx == 0
