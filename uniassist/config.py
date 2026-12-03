"""Central configuration. Every field can be overridden with an env var
named ``UNIASSIST_<FIELD>`` (e.g. ``UNIASSIST_LLM=ollama``) or a CLI flag."""
from __future__ import annotations

import os
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass
class Config:
    # data / index
    corpus_path: Path = Path("data/corpus.txt")
    index_dir: Path = Path("index")

    # chunking
    max_chars: int = 600
    overlap: int = 100

    # retrieval
    top_k: int = 4
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    min_dense_score: float = 0.30  # cosine floor so unrelated chunks are not returned
    min_bm25: float = 1.2          # abstain gate (raw BM25), tune with eval
    min_cos: float = 0.35          # abstain gate (dense cosine) when embeddings enabled

    # generation: "none" = extractive answers only (no LLM, lowest resource use)
    llm: str = "none"  # none | ollama
    ollama_model: str = "qwen2.5:1.5b"
    ollama_url: str = "http://127.0.0.1:11434"
    max_new_tokens: int = 150
    temperature: float = 0.1

    @classmethod
    def from_env(cls, **overrides) -> "Config":
        cfg = cls()
        for f in fields(cls):
            raw = os.getenv(f"UNIASSIST_{f.name.upper()}")
            if raw is None:
                continue
            cur = getattr(cfg, f.name)
            if isinstance(cur, bool):
                val = raw.lower() in {"1", "true", "yes"}
            elif isinstance(cur, int):
                val = int(raw)
            elif isinstance(cur, float):
                val = float(raw)
            elif isinstance(cur, Path):
                val = Path(raw)
            else:
                val = raw
            setattr(cfg, f.name, val)
        for key, val in overrides.items():
            if val is not None:
                setattr(cfg, key, Path(val) if isinstance(getattr(cfg, key), Path) else val)
        return cfg
