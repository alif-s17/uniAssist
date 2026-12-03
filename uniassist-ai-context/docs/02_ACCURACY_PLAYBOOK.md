# Accuracy Playbook — ordered fixes (F1 → F9)

Do them in order. After each: `pytest -q`, `python eval/run_eval.py`, run `eval/regression_cases.json`, record numbers in the tracker.
Expected effect is a *hypothesis* until you measure it.

## F0. Measure first
Build the eval (docs/05_EVAL_SPEC.md). Record baseline hit@4, MRR, abstain accuracy. No fix is "done" without a before/after.

## F1. Record builder (replaces line-boundary chunking)  — fixes Q2, Q3
Problem: course title comes before `Course Code:`; chunker glues it to the previous course.
Do:
- Write `uniassist/records.py::build_course_records(lines)` with a **look-ahead**: a title line `^[A-Z]{2,4} ?\d{3,4}: .+` that is followed (within 2 lines) by `Course Code:` starts a new record; the block ends at the next title line / `Course Code &` line.
- Handle all 3 layouts (docs/03_CORPUS_SCHEMA.md).
- Each record → one chunk with a header: `[Course CSE 4509 – Operating Systems | Credits 3.00 | Prerequisite: …]` followed by the description.
Done when: R01–R03 in regression cases pass; no chunk begins with `Prerequisite:`/`Credit` lines.

## F2. Clean repeated fields — fixes Q6
- Collapse `Name: X Designation: Y Room: Z Email: E Name: X …` to one group (detect repeat of the first label; keep first occurrence, merge extra fields like PABX if new).
- Strip stray `"` and CR. Normalize whitespace and en/em dashes.
Done when: no answer or chunk contains the same `Name:` value twice in a row.

## F3. Tokenizer: stemming + codes + synonyms — fixes Q1
- Light stemmer (plural/-ing/-ed; keep codes like `CSE4509`, `4509`).
- Normalize course codes: `CSE4509`, `cse 4509`, `CSE-4509` → `CSE 4509` in both corpus and query.
- `data/synonyms.yaml` built from abbreviations that occur in the corpus (CSE, EEE, SoBE, SoSE, SoHSS, VC, Pro-VC, fee↔tuition, deadline↔last date, prerequisite↔prereq, mentor↔advisor). Expand queries; don't expand documents.
Done when: "prerequisites"/"prereq"/"pre-requisite" all hit the same chunk.

## F4. Router + typed lookups — fixes Q2, Q4, Q5, Q7, Q8, Q9
- `uniassist/router.py`: rules → `{intent, entities}`. Intents: `id_lookup`, `faculty`, `course`, `calendar`, `fees`, `office`, `general`.
  - course: regex for code or fuzzy title match against the course table.
  - faculty: role words (Vice Chancellor, Dean, Head, Registrar, Director) + department/school entity; or a person name (fuzzy).
  - calendar: month/semester words + event words (exam, admission, holiday, registration).
- Typed answer templates, no LLM:
  - course → `CSE 4509 – Operating Systems: 3.00 credits. Prerequisite: …`
  - faculty → `<Name>, <Designation>. Room …, PABX …, Email …`
  - calendar → `<Event>: <date> (<year/semester>)`
- Ambiguity: if ≥2 courses/people match with similar score, **list them** and ask which (e.g., same title in two departments).
- Role queries must outrank news text: typed record wins over free text.
- Offices: answer with the office record (head/registrar/contact row first), not an arbitrary staff member.
Done when: R01–R09 pass in typed route.

## F5. Confidence gate (abstain) — fixes Q10
- Use **raw BM25 score** (normalize by query length / top score of a random baseline) and **dense cosine**; never RRF score.
- Gate: BM25 top < `min_bm25` **and** (no dense or cosine < `min_cos`) → `no_answer`. Also require at least 1 non-generic query token to appear in the top chunk (generic = "what, when, university, student…").
- Tune thresholds on the out-of-scope questions + in-scope questions; report precision/recall of abstain.
Done when: ≥ 95% of out-of-scope refused with ≤ 5% of in-scope refused (on your eval set).

## F6. Fee & rule records
- Parse `Tk.` amounts with their label (admission fee, caution money, per-credit rate, installments) into `fees.json`; keep formula text ("Tuition = credits × rate") as one record.
- Fees question → fee record first, installment rules second.

## F7. Answer composer (extractive) — fixes Q1, Q6
- Answer comes from the **matched field/sentence**, not 2 random lines: pick the field whose label matches the question (prerequisite → `Prerequisite:` line).
- Max 1 source in the main answer; others go to "More sources". De-duplicate text; ≤ 400 chars; no raw `Name:` dumps (format them).
- If LLM enabled: numbered context, require `[n]` citations, ≤ 3 sentences; temperature ≤ 0.1.

## F8. Verification + freshness
- Post-check every number/date/email/room in an LLM answer exists in the cited chunks; otherwise fall back to extractive.
- Store `year`/`semester` for calendar records. If the date is older than today → append "This date is from <year>; check the current academic calendar."

## F9. Dense retrieval + (optional) rerank
- Turn on embeddings (`bge-small-en-v1.5` or `multilingual-e5-small` if Bengali matters); cache vectors; compare A vs B on your eval.
- Optional cross-encoder rerank of top-20 behind a flag; keep only if hit@4 gain justifies latency.

## Expected order of impact (hypothesis — verify with eval)
F1+F2 (data) ≈ F4 (typed) > F5 (abstain, big for trust) > F3 > F7 > F8 > F9.

## Do-not-do list
- Don't raise `top_k` to "fix" misses; it makes extractive answers noisier.
- Don't ask a small LLM to do ID-range or numeric comparisons.
- Don't merge duplicate staff by name only (different people share names/roles across departments).
- Don't tune thresholds on the same questions you report as results — keep a hold-out set.
