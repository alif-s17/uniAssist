"""Build, save and load the on-disk index.

Layout of ``index/``::

    chunks.json      list[str]          text chunks
    ids.json         list[dict]         parsed mentor/advisor ID-range records
    embeddings.npy   float32 [n, dim]   only when built with --embeddings
    meta.json        build info
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional

import numpy as np

from . import __version__
from .config import Config
from .idlookup import extract_records
from .ingest import chunk_lines, load_lines


@dataclass
class IndexData:
    chunks: List[str]
    records: List[Dict]
    embeddings: Optional[np.ndarray]
    meta: Dict


def build_index(cfg: Config, use_embeddings: bool = False, log: Callable[[str], None] = print) -> Dict:
    t0 = time.time()
    corpus = Path(cfg.corpus_path)
    if not corpus.exists():
        raise FileNotFoundError(
            f"Corpus not found: {corpus}. Put your text file there or pass --corpus "
            f"(a demo file ships in data/sample_corpus.txt)."
        )
    lines = load_lines(corpus)
    chunks = chunk_lines(lines, cfg.max_chars, cfg.overlap)
    records = extract_records(lines)
    log(f"{len(lines)} cleaned lines -> {len(chunks)} chunks, {len(records)} mentor/advisor records")

    out = Path(cfg.index_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    (out / "ids.json").write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")

    emb_path = out / "embeddings.npy"
    if use_embeddings:
        from .retrieval import SentenceEmbedder

        log(f"Embedding with {cfg.embed_model} (first run downloads the model)...")
        vecs = SentenceEmbedder(cfg.embed_model).encode_docs(chunks)
        np.save(emb_path, vecs)
    elif emb_path.exists():
        emb_path.unlink()  # stale embeddings from an older build

    meta = {
        "version": __version__,
        "corpus": str(corpus),
        "n_lines": len(lines),
        "n_chunks": len(chunks),
        "n_id_records": len(records),
        "max_chars": cfg.max_chars,
        "overlap": cfg.overlap,
        "embeddings": bool(use_embeddings),
        "embed_model": cfg.embed_model if use_embeddings else None,
        "build_seconds": round(time.time() - t0, 2),
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    log(f"Index saved to {out}/ in {meta['build_seconds']}s")
    return meta


def load_index(index_dir: Path) -> IndexData:
    d = Path(index_dir)
    if not (d / "chunks.json").exists():
        raise FileNotFoundError(f"No index in {d}/. Run: python -m uniassist ingest")
    chunks = json.loads((d / "chunks.json").read_text(encoding="utf-8"))
    records = json.loads((d / "ids.json").read_text(encoding="utf-8")) if (d / "ids.json").exists() else []
    emb = np.load(d / "embeddings.npy") if (d / "embeddings.npy").exists() else None
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
    return IndexData(chunks=chunks, records=records, embeddings=emb, meta=meta)
