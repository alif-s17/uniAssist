# UniAssist AI Context Pack

Drop these files into your repo (same folder as `uniassist/`) so an AI coding agent knows the project and works on **accuracy** first.

```
AGENTS.md              ← OpenCode / Cursor / Codex style agents read this automatically
CLAUDE.md              ← same content, for Claude Code
docs/01…07_*.md        ← diagnosis, playbook, corpus schema, architecture, eval spec, prompts, API
eval/regression_cases.json
```

## Use
```bash
cp -r uniassist-ai-context/* /path/to/uniassist-rag/        # AGENTS.md, CLAUDE.md, docs/, eval/regression_cases.json
cd /path/to/uniassist-rag && git add -A && git commit -m "Add AI context pack"
```
Then open your agent in the repo and paste **P0** from `docs/06_PROMPT_LIBRARY.md`. Continue P1 → P8 in order. One prompt per session.

## Privacy
Do not commit your real `corpus.txt`, `index/`, real emails/IDs, or `eval/questions_real.json`. Regression cases marked `local_only` use real-corpus wording; mirror them with fictional records in `data/sample_corpus.txt` so CI can run them.

## What is measured vs. assumed
Measured: corpus line counts, 10-question probe, the failed regex experiment, identical RRF scores. Assumed (verify with eval): the expected impact order of fixes.
