# AGENTS.md — UniAssist (read this first, every session)

UniAssist = offline-first RAG chatbot for a university (corpus = UIU handbook/faculty/course/calendar data).
Backend: Python (`uniassist/`), Flask API. Frontend (to build): Expo React Native in `/app` (web + mobile).
**Top priority: correct, grounded answers.** Second: a clean demo for GitHub.

## Pipeline today
question → `idlookup` (deterministic student-ID → mentor/advisor) → `retrieval` (BM25 + optional dense, RRF) → `bot` (extractive lines or optional Ollama LLM).
Index in `index/`: chunks.json, ids.json, embeddings.npy, meta.json.

## Pipeline target (see docs/04_TARGET_ARCHITECTURE.md)
question → normalize → **router** (intent + entities) → **typed lookup** (faculty / course / calendar / ID) → else **retrieve** (BM25+dense, filters) → **confidence gate** → **compose answer** (extractive or LLM with citations) → **verify** (numbers/emails must appear in sources) → answer + sources.

## Non-negotiable rules
1. Student-ID → advisor stays deterministic code. Never LLM.
2. If evidence is weak, answer `no_answer`. A wrong confident answer is worse than "I don't know".
3. Facts like email, room, phone, credits, prerequisites, dates come from **typed records**, not from free-text guessing.
4. Never use the RRF score as confidence (it is rank-based; identical for every query). Use raw BM25 score and dense cosine.
5. Every answer returns sources `{id,title,text,score}`.
6. Keep Lite mode working (no torch, no GPU, only numpy/rank-bm25/flask/requests).
7. Real corpus data is PRIVATE: never commit `data/corpus.txt`, `index/`, real emails/IDs, or real-data eval files. Tests and demos use `data/sample_corpus.txt` (fictional).
8. Don't claim accuracy numbers you did not measure. Use `python eval/run_eval.py`.

## How to work
- One task per session. Read the matching section of docs/ first.
- Smallest change that completes the task; don't refactor unrelated files.
- Add/adjust pytest tests. Run `python -m pytest -q` and `python eval/run_eval.py` before saying done.
- If eval hit@k or any regression case in `eval/regression_cases.json` gets worse, fix or revert.
- Show: files changed, commands run, before/after metric.

## Docs map
| File | Use |
|---|---|
| docs/01_ACCURACY_DIAGNOSIS.md | Observed wrong answers + root causes (measured on the real corpus) |
| docs/02_ACCURACY_PLAYBOOK.md | Ordered fixes with acceptance tests |
| docs/03_CORPUS_SCHEMA.md | Record formats in the corpus + parsing rules |
| docs/04_TARGET_ARCHITECTURE.md | Modules, data classes, scoring, answer composer |
| docs/05_EVAL_SPEC.md | Eval format + metrics + regression cases |
| docs/06_PROMPT_LIBRARY.md | Copy-paste prompts per fix |
| docs/07_API_CONTRACT.md | `/api/v1` contract for the app |
