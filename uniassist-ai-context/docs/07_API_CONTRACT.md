# API Contract v1 (the app is built against this)

Base: `http://<host>:7860/api/v1` · JSON · errors: `{"error":{"code","message"}}` with proper status (400 invalid, 429 rate limit, 503 index missing).

```
GET  /health
  -> {"status":"ok","chunks":int,"records":int,"dense_retrieval":bool,"llm":str|null,"corpus_updated":"YYYY-MM-DD"|null}

POST /ask   {"question":str(≤500), "history":[{"role":"user|assistant","text":str}]?}
  -> {"id":str,"answer":str,
      "route":"id_lookup|typed|extractive|llm|no_answer",
      "confidence":0..1,
      "notes":[str],                         // e.g. freshness warning, ambiguity hint
      "sources":[{"id","title","text","type","score"}]}

GET  /advisor/{student_id}
  -> {"found":bool,"matches":[{"role","name","email","room","initial"}]}

POST /feedback {"answer_id":str,"rating":"up|down","comment":str?}  -> {"ok":true}
```
Later (typed lists for app screens): `GET /faculty?q=`, `GET /courses?q=|code=`, `GET /calendar?month=`.

CORS: allow origins from env `UNIASSIST_CORS_ORIGINS` (default `*` in dev). Mobile apps call the laptop IP (e.g. `http://192.168.x.x:7860`); run the server with `--host 0.0.0.0`.
Rate limit and 500-char question limit stay on.

## UI requirements derived from the contract
- Show a badge from `route`: id_lookup/typed → "Direct answer", extractive/llm → "From documents", no_answer → "Not found".
- Show `notes` under the answer; show `confidence` only as a subtle indicator (don't present low confidence as fact).
- Sources open in a bottom sheet (phone) / side panel (web).
