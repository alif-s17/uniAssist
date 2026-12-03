# Target Architecture (accuracy-first)

## Module map
```
uniassist/
  ingest.py      clean lines (dedupe fields, strip quotes) -> Line[]
  records.py     build typed records from Line[] (course/faculty/office/event/fee/advisor) + chunks with headers
  idlookup.py    (existing) deterministic student-ID -> advisor
  normalize.py   course-code normalization, synonyms, stemming, query cleaning
  router.py      intent + entities (rules)
  lookup.py      typed lookups over records.json (fuzzy name/title match)
  retrieval.py   BM25 (+dense) with metadata filters; returns raw scores
  confidence.py  abstain gate (raw BM25/cosine thresholds)
  compose.py     extractive/typed answer builders, ambiguity lists, freshness notes
  verify.py      post-check LLM answers against sources
  bot.py         orchestration
  server.py      /api/v1
```

## Data classes
```python
@dataclass
class Chunk:   id: str; text: str; title: str; type: str   # course|faculty|office|event|fee|text
               meta: dict; source_line: int
@dataclass
class Hit:     chunk: Chunk; bm25: float; cosine: float|None; fused: float
@dataclass
class Intent:  name: str; entities: dict; confidence: float
@dataclass
class Source:  id: str; title: str; text: str; type: str; score: float
@dataclass
class Answer:  text: str; route: str; confidence: float; sources: list[Source]; notes: list[str]
```

## Flow in `Bot.ask(question, history=None)`
```
q = normalize(question)
if history: q = resolve_followup(q, history)           # D5, rule-based pronouns first
if ids := find_ids(q) and lookup(...): return advisor answer        # route=id_lookup
intent = router.classify(q)
if intent.name in {course, faculty, calendar, fees, office}:
    result = lookup.run(intent)                         # typed records
    if result.confident and not result.ambiguous: return typed answer       # route=typed
    if result.ambiguous: return "I found several matches: …" (list, ask which)
hits = retriever.search(q, k=top_k, filters=intent.filters)
if not confidence.passes(hits, q): return NO_ANSWER     # route=no_answer
answer = compose.extractive(hits, q)  or  llm_answer(hits, q)
if llm and not verify.ok(answer, hits): answer = compose.extractive(hits, q)
return answer with sources + freshness notes
```

## Scoring and confidence
- `bm25`: raw `BM25Okapi.get_scores` value. Keep per-hit.
- `cosine`: dense similarity (if enabled).
- `fused`: RRF only for **ranking**, never for gating.
- Gate (tune on eval): abstain if `top.bm25 < T_bm25` and (`cosine is None` or `cosine < T_cos`); also abstain if no non-generic query token appears in the top chunk.
- Report in the API: `confidence` = normalized combination in 0..1 (document the formula in code).

## Chunk header format (indexed with the text)
```
[Course CSE 4509 – Operating Systems | Credits 3.00 | Prerequisite: …]
[Faculty: <Name> – <Designation> – <Unit>]
[Calendar 2025 – Trimester: Summer] 
[Fees]
```
Header tokens are part of BM25 text so "CSE 4509", "Dean", "SoBE" match by metadata too.

## Answer templates (typed, no LLM)
- course: `{code} – {title}: {credits} credits. Prerequisite: {prereq or "none listed"}.`
- faculty: `{name}, {designation}. Room {room}; PABX {pabx}; Email {email}.`
- event: `{event}: {date}. (Source year: {year})`
- fee: `{label}: Tk. {amount} {unit}.`
Rules: no duplicated fields, ≤ 400 chars, one primary source, others listed under "More sources".

## Config additions (`config.py`)
`min_bm25`, `min_cos`, `rerank: bool`, `answer_max_chars=400`, `stale_year_warning: bool`, `synonyms_path`.

## Test layout
`tests/test_records.py` (each layout), `test_router.py` (≥5 phrasings per intent), `test_lookup.py`, `test_confidence.py`,
`test_compose.py` (no duplicates, length), `test_regression.py` (loads eval/regression_cases.json against the **sample** corpus).
