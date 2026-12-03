# Corpus Schema (observed in the real corpus; examples use placeholders)

Counts are line counts from the real `corpus.txt` (25,092 lines). Treat as approximate.

## Layout summary
| Record type | Signature | Approx. lines |
|---|---|---|
| Course – layout A | `CODE: Title` line, then `Course Code: CODE`, `Credit Hour: n`, `Prerequisite: …`, description | title 333, `Course Code:` 198 |
| Course – layout B | `Course Code & Title CODE Title`, `Credits n`, `Prerequisite …`, `Contents …` | 329 |
| Course – layout C (curriculum list) | `<n> CODE Title <credits>` e.g. `1 ENG 1011 English I 3.0` | 268 |
| Faculty / staff | `[Office prefix]  Name: …  Designation: …  Room: …  PABX: …  Email: …` (fields often **repeated** 2–3×) | `Designation:` 354 |
| Committee / leadership | `Name: …  Designation: …  Membership Status: …` | ~20+ |
| Mentor/advisor (one-line) | `Faculty: Name  Initial: AB  Room: n  Email: …  Student ID Range(s): a-b` | parsed 79 records |
| Mentor/advisor (block) | `Advisor Name:` + `Email:` + `Student ID Ranges:` + range lines + `---` | |
| Calendar | `Nth Admission Test: <date> – Last Date of Admission: <date>`; tab-separated `date \t weekday` rows; `Holiday: …`; `Event:`/`Date(s):`/`Day(s):` | 774 tab rows, 17 admission lines |
| Fees | lines with `Tk.`; "Calculation of Trimester Tuition Fee = No. of credits × …" | 99 `Tk.` lines |
| Free text / news | paragraphs, photo captions, welcome banners | most of the 21,600 unlabelled lines |

## Placeholder examples (shape only)
```
# layout A
CSE 0000: Example Course Title
Course Code: CSE 0000
Credit Hour: 3.00
Prerequisite: CSE 0000   (or N/A, or empty)
<description paragraph…>

# layout B
Course Code & Title CSE 0000 Example Course Title
Credits 3.0
Prerequisite CSE 0000
Contents …

# staff
Office of the Registrar  Name: A. Person  Designation: Deputy Registrar  Room: 000  PABX: 0000  Email: person@example.edu
(…same fields repeated again on the same line…)

# calendar
1st Admission Test: Apr 25, 2025 (Fri) - Last Date of Admission: May 07, 2025 (Wed)
Jul 27 - Aug 9, 2025<TAB>Sun - Sat
Final Exam
```

## Target typed records (`index/records.json`)
```json
{"course":  {"id","code","title","credits","prerequisites":[],"description","layout","source_line"},
 "faculty": {"id","name","designation","role_tags":["dean","head"],"unit","school","room","pabx","emails":[],"source_line"},
 "office":  {"id","name","head","room","phone","email"},
 "event":   {"id","event","date_start","date_end","year","semester","source_line"},
 "fee":     {"id","label","amount_tk","unit","notes","source_line"},
 "advisor": {"role","name","initial","room","email","ranges":[[lo,hi]]}}
```
Every record keeps `source_line` (for citations and debugging) and `text` (what is embedded/BM25-indexed, with header).

## Parsing rules
1. Keep IDs/ranges as **strings** (leading zeros). Same-length check, span ≤ 2000, `lo ≤ hi`; log rejected ranges with line numbers.
2. Course code regex: `\b([A-Z]{2,4})\s?-?(\d{3,4}[A-Z]?)\b` → normalize to `CSE 4509`.
3. Prerequisite value: split on `,`/`and`/`&`; map `N/A`, `None`, empty → `[]`.
4. Credits: float from `3`, `3.0`, `3.00`; labs usually 1.0.
5. Emails: keep all (a person can have 2); lowercase.
6. Dedupe repeated field groups in a line before parsing.
7. Same course appearing in layouts A, B and C → merge by normalized code; prefer layout A/B fields, use C only to fill credits/title.
8. Ambiguous title (same title, different code) → keep both records; router lists them.
9. Quote/CR cleanup: strip `\x00`, `\r`, wrapping `"`.
10. Unparsed lines go to `index/unparsed.txt` for manual review; log parse rate (target ≥ 95% for courses & staff).

## Privacy
This file contains only shapes. The real corpus includes staff names/emails/room numbers and student ID ranges → keep private; the public repo ships `data/sample_corpus.txt` (fictional) using these same layouts.
