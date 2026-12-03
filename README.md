# 🎓 UniAssist

A lightweight, offline-first RAG chatbot for university information — admissions, fees, courses, academic calendar, and student-ID advisor lookups.

Designed to run on a low-end laptop with no GPU and no internet. Default mode needs only Python and ~4 small packages (no PyTorch). Heavier features (embeddings, local LLM) are opt-in.

---

## Features

- **Hybrid retrieval** – BM25 keyword search, optionally fused with dense embeddings via RRF.
- **Deterministic student-ID lookup** – ID → mentor/advisor via code, not an LLM.
- **Three resource tiers** – keyword-only, +embeddings, +local LLM.
- **Honest answers** – says "I don't have enough information" instead of guessing; shows sources.
- **Local web UI + CLI + JSON API**, works offline.
- Tested (`pytest`), CI-ready.

---

## Quick start

```bash
git clone https://github.com/alif-s17/uniAssist.git && cd uniAssist
python -m venv .venv && pip install -r requirements.txt
python -m uniassist ingest --corpus data/sample_corpus.txt
python -m uniassist ask "What is the tuition fee per credit?"
python -m uniassist serve  # → http://127.0.0.1:7860
```

---

## Commands

```text
python -m uniassist ingest [--corpus F] [--embeddings]
python -m uniassist ask "question" [--sources]
python -m uniassist chat
python -m uniassist serve [--port 7860]
```

---

## Project layout

`uniassist/` — ingest, idlookup, retrieval, index, llm, bot, server, cli
`data/` — sample_corpus.txt (fictional)
`eval/` — questions.json + run_eval.py
`tests/` — pytest suite

---

## License

MIT — see [LICENSE](LICENSE).

---

## Author

Md. Alif Hossain Sagar — [@alif-s17](https://github.com/alif-s17)