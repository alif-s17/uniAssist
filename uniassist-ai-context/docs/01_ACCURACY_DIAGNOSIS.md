# Accuracy Diagnosis (measured on the real corpus with the current code)

Method: ingest real `corpus.txt` (25,092 lines → 19,256 cleaned → 3,041 chunks), ask 10 typical questions, inspect top chunks and answer.
These are observations from a small probe, not a benchmark. Re-run them via `eval/regression_cases.json`.

| # | Question | What happened | Root cause | Fix (playbook) |
|---|---|---|---|---|
| 1 | "What are the prerequisites of CSE 4509?" | Right course chunk found, but the answer showed `Course Code`/`Credit Hour` and **omitted the Prerequisite line**; a second course (CSE 3522) was mixed in | `best_lines` picks lines by token overlap with no stemming ("prerequisites" ≠ "Prerequisite"); answer concatenates 2 chunks | F3, F7 |
| 2 | "How many credits is Operating Systems?" | Returned syllabus text and a curriculum list instead of "3.00" | Title (`CSE 4509: Operating Systems`) is not attached to the record that holds the credits | F1, F4 |
| 3 | "computer networks course prerequisite" | Top chunk was a different course (`CSE 4510`) with the Computer Networks **title glued to the end of the previous block** | Title line comes **before** `Course Code:` but the chunker attaches it to the **previous** chunk | F1 |
| 4 | "Who is the head of the CSE department?" | Top hit was a news banner; the right person was a different chunk; another dept head also matched | No intent routing; no entity filter (department) | F4, F5 |
| 5 | "What is the email of the Vice Chancellor?" | Top hit was a photo-caption news sentence; the correct staff record was 2nd; answer used the caption | Free-text news outranks the structured record; no typed lookup | F4 |
| 6 | "Who is the Dean of SoBE?" | Correct record, but the answer printed `Name/Designation/Room/Email` **twice** | Repeated field groups inside one line | F2 |
| 7 | "tuition fee per credit" | Returned installment rules instead of the per-credit rate | Fee info split across several chunks; no fee record | F4, F6 |
| 8 | "When is the last date of admission?" | Listed several test rounds from 2025 mixed together, no year/semester label | Calendar rows not structured; no staleness handling | F4, F8 |
| 9 | "How can I contact the Registrar office?" | Returned individual staff (e.g., a technician) not the office contact | Office vs person not distinguished; no ranking by seniority/role | F4 |
| 10 | "What is the capital of Mars" | Returned unrelated "capital budgeting" text as an answer | **No abstain**: any BM25 score > 0 is returned; RRF score identical for all queries (0.0164) so it can't gate | F5 |

## Experiment log (so you don't repeat failed fixes)
- **Tried:** adding `[A-Z]{2,4} ?\d{3,4}:` to `BOUNDARY_RE` and light stemming in `tokenize`. **Result:** chunks went 3,041 → 3,212 but the title line became its **own chunk**, separate from its `Course Code:` block. Still wrong for Q3. **Lesson:** needs a look-ahead *record builder* (title line + following block = one record), not just a boundary regex.
- **Observed:** RRF scores for the top-2 hits were 0.0164 and 0.0161 for *every* query (relevant or not) → rank-only score. Confidence must use raw BM25/cosine.

## Corpus facts that drive the fixes
- 3 course layouts coexist (see docs/03_CORPUS_SCHEMA.md); at least two titles can match one phrase (e.g., a "Computer Networks" course exists under two departments) → answer must handle ambiguity.
- Calendar dates in the corpus are from specific years; a question asked today may get an out-of-date date → store the year and warn.
- Faculty lines repeat fields 2–3×; 219 lines exceed 600 chars; some lines wrapped in stray quotes.
