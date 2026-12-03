# 🎓 UniAssist

**A lightweight, offline-first RAG chatbot for university information** — admissions, fees, courses,
academic calendar, and instant *"who is my advisor?"* lookups by student ID.

Designed to run on a **low-end laptop with no GPU and no internet**: the default mode needs only
Python and ~4 small packages (no PyTorch). Heavier features (embeddings, a local LLM) are opt-in.

> Grew out of a Kaggle prototype ([`notebooks/`](notebooks/original_kaggle_prototype.ipynb)) that needed a GPU
> and a 3B-parameter model. This version keeps the ideas and makes them fast, testable and portable.

## Features

- **Hybrid retrieval** – BM25 keyword search, optionally fused with dense embeddings via Reciprocal Rank Fusion.
- **Deterministic student-ID lookup** – ID → mentor/advisor is done with code, not by a language model
  (small LLMs are unreliable at numeric range checks). Parsed once at ingest time, not on every query.
- **Three resource tiers** – pick what your hardware can handle (see below).
- **Honest answers** – says *"I don't have enough information"* instead of guessing; every answer shows its sources.
- **Robust data handling** – cleans scraped text, supports two ID-range layouts, and **rejects typo'd ranges**
  (a single bad range like `012192001-021192051` would otherwise match millions of IDs).
- **Local web UI + CLI + JSON API**, no CDN, works offline.
- Tested (`pytest`), CI-ready, with a small retrieval benchmark.

## How it works

```mermaid
flowchart LR
    Q[Question] --> I{Contains a<br/>student ID?}
    I -- "range matches" --> A1[Direct answer<br/>mentor / advisor]
    I -- no --> R[Hybrid retrieval<br/>BM25 + optional embeddings<br/>→ RRF fusion]
    R --> G{LLM enabled?}
    G -- yes --> L[Local LLM via Ollama<br/>answers from top chunks only]
    G -- no --> E[Extractive answer<br/>best lines + sources]
```

## Quick start (any machine)

```bash
git clone https://github.com/<you>/uniassist.git && cd uniassist
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1) try it on the bundled FICTIONAL sample data
python -m uniassist ingest --corpus data/sample_corpus.txt
python -m uniassist ask "What is the tuition fee per credit?"
python -m uniassist ask "0012520050"
python -m uniassist serve                               # → http://127.0.0.1:7860

# 2) use your own data
cp /path/to/corpus.txt data/corpus.txt
python -m uniassist ingest
python -m uniassist serve
```

Optional: `pip install -e .` gives you a `uniassist` command (`uniassist serve`).

## Pick a mode for your hardware

| Mode | Install / run | Extra RAM (approx.) | Quality |
|------|---------------|---------------------|---------|
| **A. Keyword only** (default) | `pip install -r requirements.txt` | tens of MB | Good for factual lookups where the question shares words with the text |
| **B. + embeddings** | `pip install -r requirements-embeddings.txt` then `ingest --embeddings` | ~0.5–1 GB while running | Better on paraphrased questions ("cost of studying" ↔ "tuition fee") |
| **C. + local LLM** | install [Ollama](https://ollama.com), `ollama pull qwen2.5:0.5b`, run with `--llm ollama --model qwen2.5:0.5b` | ~1–2 GB (model dependent) | Natural-language answers instead of extracted lines |

Tips for weak machines: start with **A**; if you want an LLM try `qwen2.5:0.5b` or `qwen2.5:1.5b`
(`llama3.2:1b` also works). The context window is capped at 2048 tokens and `top_k` defaults to 4 to
keep memory and latency down. Embedding is a one-off cost at ingest time and is cached on disk.
Measure on your own device with `python eval/run_eval.py`.

## Commands

```text
python -m uniassist ingest [--corpus F] [--embeddings] [--max-chars N]   build the index
python -m uniassist ask "question" [--sources]                           one-off question
python -m uniassist chat                                                 terminal chat
python -m uniassist serve [--host 127.0.0.1] [--port 7860]               web UI + API
        common flags: --index-dir D  --llm {none,ollama}  --model TAG  --top-k N
```

Every option can also be set with an environment variable, e.g. `UNIASSIST_LLM=ollama`,
`UNIASSIST_OLLAMA_MODEL=qwen2.5:0.5b` (see [`config.py`](uniassist/config.py)).

### HTTP API

```bash
curl -s localhost:7860/api/ask -H 'Content-Type: application/json' -d '{"question":"library hours"}'
# {"answer": "...", "route": "extractive", "sources": ["..."]}
curl -s localhost:7860/api/health
```

`route` is one of `id_lookup`, `llm`, `extractive`, `no_answer`.

## Project layout

```text
uniassist/
  ingest.py      clean + chunk text
  idlookup.py    parse mentor/advisor ID ranges, deterministic lookup
  retrieval.py   BM25 + optional dense search + RRF fusion
  index.py       build / load the on-disk index
  llm.py         optional Ollama client (plain HTTP)
  bot.py         orchestration (ID fast-path → retrieval → LLM / extractive)
  server.py      Flask API   |  static/index.html  web UI   |  cli.py  CLI
data/            sample_corpus.txt (fictional); put your corpus.txt here (git-ignored)
eval/            questions.json + run_eval.py (retrieval hit@k, ID/route checks)
tests/           pytest suite
notebooks/       original Kaggle prototype (outputs stripped)
```

## Testing & evaluation

```bash
pip install -r requirements-dev.txt
python -m pytest -q
python eval/run_eval.py                 # on the sample corpus
python eval/run_eval.py --corpus data/corpus.txt --questions my_questions.json
```

`eval/questions.json` ships with questions for the *fictional* sample data, so it is a regression/smoke test,
**not** a claim about accuracy on real data. To measure real quality, write 20–50 questions about your own
corpus in the same format (`{"q": "...", "expect": "text that must be retrieved"}`) and run the command above.

## Limitations

- Keyword search misses paraphrases; enable embeddings (mode B) for those.
- Extractive answers are the best-matching lines, not a written summary; small LLMs (mode C) can still
  misread or hallucinate — always check the shown sources for anything important.
- The ID lookup relies on ranges being present in the corpus; wrong ranges in the source produce wrong answers
  (suspicious ones are rejected and logged at ingest, but cannot all be detected).
- No conversation memory: each question is answered independently.
- The bundled Flask server is meant for local use, not for exposure to the public internet.

## Roadmap ideas

- [ ] Conversation memory / follow-up questions
- [ ] Cross-encoder reranker (optional)
- [ ] Bengali / multilingual embeddings
- [ ] Streaming LLM responses in the UI
- [ ] Docker image

## License

MIT — see [LICENSE](LICENSE). Replace `<YOUR NAME>` in the license file.
Only publish data you are allowed to redistribute (see [`data/README.md`](data/README.md)).
