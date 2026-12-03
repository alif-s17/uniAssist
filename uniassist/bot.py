"""Orchestration: ID fast-path -> retrieval -> confidence gate -> (LLM | extractive)."""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from typing import List, Optional

from .config import Config
from .idlookup import find_ids, format_match, lookup
from .index import IndexData, load_index
from .retrieval import Retriever, SentenceEmbedder, tokenize

NO_ANSWER = "I don't have enough information about that in my documents."

PROMPT = (
    "You are an assistant for a university. Answer the question using ONLY the context below. "
    "If the context does not contain the answer, reply exactly: " + NO_ANSWER + " "
    "Be brief and factual.\n\nContext:\n{context}\n\nQuestion: {question}\nAnswer:"
)

GENERIC_TOKENS = {
    "what","which","who","whom","when","where","how","do","does","did","can","could","should","would",
    "is","are","was","were","be","been","the","a","an","of","in","on","at","to","for","from","by","with",
    "and","or","about","tell","please","me","my","i","we","our","you","your","university","student",
    "information","info","details","regarding","related","know","give","list"
}
# Common domain words that appear across many docs; they don't prove the specific entity asked about.
DOMAIN_COMMON = {
    "tuition","fee","fees","admission","course","courses","credit","credits","program","programs",
    "semester","trimester","campus","library","exam","exams","grade","faculty",
    "office","contact","email","phone","room","date","application","registration","scholarship",
    "waiver","id","card","student","students","undergraduate"
}
_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


@dataclass
class Answer:
    text: str
    route: str  # id_lookup | llm | extractive | no_answer
    sources: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"answer": self.text, "route": self.route, "sources": self.sources}


def best_lines(chunk: str, query: str, max_lines: int = 2, max_chars: int = 400) -> str:
    """Pick the chunk lines that overlap most with the query (cheap extractive answer)."""
    q = set(tokenize(query))
    lines = [ln for ln in chunk.splitlines() if ln.strip()]
    scored = sorted(
        ((len(q & set(tokenize(ln))), -i, ln) for i, ln in enumerate(lines)), reverse=True
    )[:max_lines]
    picked = [ln for _, _, ln in sorted(scored, key=lambda t: -t[1])]
    text = " ".join(picked) if picked else chunk
    return text if len(text) <= max_chars else text[: max_chars - 1].rstrip() + "?"


def has_grounding_token(query: str, hit_text: str) -> bool:
    q_tokens = [t for t in _TOKEN_RE.findall(query.lower()) if t not in GENERIC_TOKENS and len(t) > 1]
    if not q_tokens:
        return True
    ht = hit_text.lower()
    specific = [t for t in q_tokens if t not in DOMAIN_COMMON]
    if specific:
        # At least one entity/specific token must appear; avoids "tuition fee at Harvard" matching any tuition doc.
        return any(t in ht for t in specific)
    return any(t in ht for t in q_tokens)


def confident(hits, query: str, cfg: Config) -> bool:
    if not hits:
        return False
    top = hits[0]
    bm25_ok = top.bm25 >= cfg.min_bm25
    cos_ok = (top.cosine is None) or (top.cosine >= cfg.min_cos)
    # abstain if both weak, or if no non-generic query token appears in top chunk
    if (not bm25_ok) and (not cos_ok):
        return False
    if not has_grounding_token(query, top.text):
        return False
    return True


class Bot:
    def __init__(self, retriever: Retriever, records: List[dict], cfg: Config, llm=None):
        self.retriever = retriever
        self.records = records
        self.cfg = cfg
        self.llm = llm

    def ask(self, question: str) -> Answer:
        question = (question or "").strip()
        if not question:
            return Answer("Please type a question.", "no_answer")

        # 1) deterministic student-ID lookup
        for sid in find_ids(question):
            matches = lookup(self.records, sid)
            if matches:
                text = "\n".join(format_match(sid, m) for m in matches)
                return Answer(text, "id_lookup", [m["name"] for m in matches])

        # 2) retrieval
        hits = self.retriever.search(question, k=self.cfg.top_k)
        if not confident(hits, question, self.cfg):
            return Answer(NO_ANSWER, "no_answer")
        sources = [h.text for h in hits]

        # 3) generation (optional) or extractive fallback
        if self.llm is not None:
            context = "\n\n".join(f"[{i}] {h.text}" for i, h in enumerate(hits, 1))
            try:
                text = self.llm.generate(
                    PROMPT.format(context=context, question=question),
                    max_new_tokens=self.cfg.max_new_tokens,
                    temperature=self.cfg.temperature,
                )
                if text:
                    return Answer(text, "llm", sources)
            except Exception as exc:  # keep the app usable if Ollama dies mid-session
                print(f"[uniassist] LLM failed, using extractive answer: {exc}", file=sys.stderr)

        text = "\n\n".join(best_lines(h.text, question) for h in hits[:2])
        return Answer(text, "extractive", sources)


def load_bot(cfg: Optional[Config] = None, data: Optional[IndexData] = None) -> Bot:
    cfg = cfg or Config.from_env()
    data = data or load_index(cfg.index_dir)

    embedder, embeddings = None, data.embeddings
    if embeddings is not None:
        model = data.meta.get("embed_model") or cfg.embed_model
        try:
            embedder = SentenceEmbedder(model)
        except ImportError:
            print("[uniassist] sentence-transformers not installed -> BM25 only. "
                  "Install with: pip install -e '.[embeddings]'", file=sys.stderr)
            embeddings = None

    retriever = Retriever(data.chunks, embeddings, embedder, cfg.min_dense_score)

    llm = None
    if cfg.llm == "ollama":
        from .llm import OllamaLLM

        candidate = OllamaLLM(cfg.ollama_model, cfg.ollama_url)
        if candidate.available():
            llm = candidate
        else:
            print(f"[uniassist] Ollama not reachable at {cfg.ollama_url} -> extractive mode. "
                  f"Start it with `ollama serve` and `ollama pull {cfg.ollama_model}`.", file=sys.stderr)
    return Bot(retriever, data.records, cfg, llm)
