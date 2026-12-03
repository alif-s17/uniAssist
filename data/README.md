# Data

| File | Committed? | What it is |
|------|-----------|------------|
| `sample_corpus.txt` | yes | **Fictional** university ("Example City University"), used by the tests, the eval and the demo. |
| `corpus.txt` | **no** (git-ignored) | Your real corpus. Put it here, then run `python -m uniassist ingest`. |

## Corpus format

Plain UTF-8 text, one fact/paragraph per line. Blank lines, `\r\n`, a leading `text` CSV header,
stray quotes and long duplicate lines are cleaned automatically.

Mentor/advisor ID ranges are picked up automatically in two layouts:

```text
Faculty: Dr. A B    Initial: AB  Room: 419 (D)  Email: ab@x.edu  Student ID Range(s): 0012520001-0012520100
```

```text
Advisor Name: Prof. C D
Email: cd@x.edu
Student ID Ranges:
021162001-021162049
021221038-021221072
---
```

## Before you publish a corpus
Only commit text you are allowed to redistribute, and remove personal data (phone numbers,
private e-mail addresses, student IDs).
