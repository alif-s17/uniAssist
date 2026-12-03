# Prompt Library (accuracy tasks)

Start every session with: "Read AGENTS.md and docs/<named file>. Work only on the task below. Show files changed, commands run, before/after metric."
Run after each task: `python -m pytest -q && python eval/run_eval.py` (+ real eval locally).

## P0 — Build the eval (before any fix)
```
Read AGENTS.md and docs/05_EVAL_SPEC.md. Create scripts/validate_eval.py and extend eval/run_eval.py to the spec
(answer_correct, MRR, abstain precision/recall, per-type table, dup_rate, JSON report). Load eval/regression_cases.json too.
Create eval/questions.json for data/sample_corpus.txt with ≥ 25 items, including 5 out-of-scope.
Do not touch uniassist/ yet.
```

## P1 — Record builder (F1, F2)
```
Read AGENTS.md, docs/01_ACCURACY_DIAGNOSIS.md (Q2, Q3, Q6 + experiment log) and docs/03_CORPUS_SCHEMA.md.
Implement uniassist/records.py with a LOOK-AHEAD course record builder (title line precedes "Course Code:"), support layouts A/B/C,
and field-group de-duplication for staff lines. Emit one chunk per record with a header "[Course CODE – Title | Credits | Prerequisite]".
Write index/records.json and index/unparsed.txt; print parse rates. Add tests with fictional samples for each layout, including a
case where a title line must NOT attach to the previous course. Don't change retrieval or bot yet.
```

## P2 — Normalization, stemming, synonyms (F3)
```
Read docs/02_ACCURACY_PLAYBOOK.md F3. Add uniassist/normalize.py (course-code normalization, light stemmer, synonym expansion for QUERIES only)
and data/synonyms.yaml built only from abbreviations that occur in data/sample_corpus.txt (list others as TODO). Use it in retrieval.tokenize.
Tests: "prerequisites"/"prereq" and "CSE4509"/"cse 4509" resolve to the same tokens. Report eval deltas per type.
```

## P3 — Router + typed lookups (F4)
```
Read docs/04_TARGET_ARCHITECTURE.md and docs/02_ACCURACY_PLAYBOOK.md F4. Implement router.py, lookup.py (fuzzy name/title match, role words:
Vice Chancellor, Dean, Head, Registrar, Director + unit/department), compose.py typed templates, and wire them in bot.py before retrieval
(route="typed"). Ambiguity returns a list of candidates. Tests: ≥ 5 phrasings per intent, ambiguity case, news text must never beat a typed record.
```

## P4 — Confidence gate (F5)
```
Read docs/02_ACCURACY_PLAYBOOK.md F5. Change Retriever.search to return raw bm25 and cosine per hit (keep RRF only for ranking).
Add confidence.py with configurable thresholds (min_bm25, min_cos) plus a "no non-generic query token in top chunk" check.
Write scripts/tune_threshold.py that sweeps thresholds on non-holdout eval items and prints abstain precision/recall; apply the best values to config defaults.
Tests: out-of-scope regression cases R10, R11 return no_answer; in-scope questions are not refused.
```

## P5 — Answer composer + verification + freshness (F7, F8)
```
Read docs/02_ACCURACY_PLAYBOOK.md F7–F8. Replace best_lines with a field-aware extractive composer (question words pick the field),
max 1 primary source, ≤ 400 chars, no duplicated fields. For the Ollama path: numbered context, [n] citations, then verify.py that rejects answers
containing numbers/dates/emails/rooms not present in cited chunks (fall back to extractive). Add freshness notes for calendar records older than today.
```

## P6 — Fees (F6)
```
Parse lines with "Tk." into fee records with labels (admission fee, caution money, per-credit rate, installment rules). Fee questions return
the fee record first. Add tests with fictional fee lines. Update regression case R07 with the real expected value locally.
```

## P7 — Dense retrieval + optional rerank (F9)
```
Add dense retrieval as a documented option with cached embeddings (bge-small-en-v1.5; mention multilingual-e5-small for Bengali). Add UNIASSIST_RERANK=1
cross-encoder rerank of top-20. Produce a table: BM25 vs BM25+dense vs +rerank on hit@4, MRR, answer_correct, p95 latency. Keep Lite mode unchanged by default.
```

## P8 — API for the app
```
Read docs/07_API_CONTRACT.md. Add /api/v1/ask, /api/v1/advisor/<id>, /api/v1/health with CORS (env-configurable origins) in server.py.
Return structured sources and confidence. Keep old routes. Tests with Flask test client.
```

## Debug prompt (any wrong answer)
```
Question: "<paste>"  Bot answer: "<paste>"  Expected: "<paste>"
Trace: route chosen, router intent/entities, top-10 hits with bm25/cosine/fused, and why the right chunk ranked lower. Identify the layer at fault
(data, record builder, router, retrieval, gate, composer). Propose the smallest fix, add the question to the eval, implement, and show before/after.
```

## Review prompt (before merging)
```
Review the diff against AGENTS.md rules: ID lookup deterministic, Lite mode works, no RRF-based gating, no real data committed (grep for emails/9+ digit numbers),
tests added, eval not worse, regression cases pass. List issues by severity.
```
