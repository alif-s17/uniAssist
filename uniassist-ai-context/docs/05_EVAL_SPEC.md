# Eval Spec

## Two eval sets
| Set | Corpus | Public? | Purpose |
|---|---|---|---|
| `eval/questions.json` | `data/sample_corpus.txt` (fictional) | yes (commit) | CI gate + README numbers |
| `eval/questions_real.json` | your real `corpus.txt` | **NO** (git-ignored) | true accuracy while developing |

Add `eval/questions_real.json` and `eval/reports/` to `.gitignore`.

## Item format
```json
{"id":"c01","q":"What is the prerequisite of CSE 4509?","type":"course",
 "expect_all":["CSE 4509"],"expect_any":["Prerequisite"],"must_not":["CSE 3522"],
 "route":"typed","max_chars":400,"ambiguous":false,"holdout":false}
```
- `expect_all`: every string must appear in the **answer text** (case-insensitive).
- `expect_any`: at least one appears.
- `must_not`: none may appear (catches wrong-record answers, repeated fields, news captions).
- `route`: expected route (`typed|id_lookup|extractive|llm|no_answer`) — optional.
- `ambiguous`: answer must mention ≥ 2 candidates.
- `holdout`: not used when tuning thresholds.
- Validate every `expect_*` string exists in the corpus (`scripts/validate_eval.py`).

## Question mix (≥ 60 for real eval)
fees/admission 8 · course 12 · faculty/roles 12 · calendar 8 · office 6 · ID lookup 8 · ambiguity 4 · out-of-scope 10 (include look-alikes: "capital of Mars", "weather", "tuition at another university").
Include **paraphrases** (same fact, 3 wordings) and **abbreviation** questions (CSE, SoBE, VC).

## Metrics (run_eval.py must print)
| Metric | Definition |
|---|---|
| answer_correct | `expect_*` and `must_not` satisfied on the **answer** (not only sources) |
| hit@k | expected text in top-k retrieved chunks |
| MRR | mean 1/rank of first chunk containing the expected text |
| abstain precision / recall | `no_answer` on out-of-scope vs in-scope |
| route accuracy | route == expected |
| dup_rate | % answers with a repeated field group |
| latency p50/p95 | per question |
Per-type breakdown + list of failures with top-3 chunk titles. Save JSON to `eval/reports/<timestamp>.json`.

## Regression cases
`eval/regression_cases.json` holds the 11 failures found in docs/01. They must all pass after F1–F8 (those marked `local_only` need the real corpus; mirror them with fictional records in the sample corpus so CI can run them).

## Gate in CI
Fail if on the sample set: answer_correct < baseline − 2 points, or abstain recall < 0.9, or any regression case fails.

## Workflow when an answer is wrong
1. Add the question to the eval (with expected + must_not).
2. Trace: route → top-10 hits with bm25/cosine → why the right chunk ranked low.
3. Fix at the right layer (data → records → router → retrieval → composer).
4. Re-run the full eval; don't accept fixes that hurt other types.
