"""Corpus cleaning and chunking (pure Python, no heavy dependencies)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, List

# Lines that start a new logical record: never glue them onto the previous chunk.
BOUNDARY_RE = re.compile(
    r"^(Name|Faculty|Mentor(?: Name)?|Advisor(?: Name)?|Question|Course (?:Title|Code)|Initial)\s*:",
    re.I,
)


def clean_lines(raw: Iterable[str]) -> List[str]:
    """Strip CR/NUL/stray quotes, drop blanks, a leading CSV header and long duplicate lines."""
    out: List[str] = []
    seen = set()
    for i, ln in enumerate(raw):
        ln = ln.replace("\x00", "").strip().strip('"').strip()
        if len(ln) < 2:
            continue
        if i == 0 and ln.lower() == "text":  # leftover CSV header
            continue
        if len(ln) >= 40:  # short lines (e.g. "Textbooks") legitimately repeat
            if ln in seen:
                continue
            seen.add(ln)
        out.append(ln)
    return out


def load_lines(path: str | Path) -> List[str]:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    return clean_lines(text.splitlines())


def _tail(lines: List[str], overlap: int) -> List[str]:
    """Whole trailing lines whose total length fits in ``overlap`` characters."""
    tail: List[str] = []
    total = 0
    for ln in reversed(lines):
        if total + len(ln) + 1 > overlap:
            break
        tail.insert(0, ln)
        total += len(ln) + 1
    return tail


def split_long(text: str, max_chars: int, overlap: int) -> List[str]:
    """Split one very long line on word boundaries."""
    if len(text) <= max_chars:
        return [text]
    pieces: List[str] = []
    cur: List[str] = []
    size = 0
    for word in text.split(" "):
        if cur and size + len(word) + 1 > max_chars:
            pieces.append(" ".join(cur))
            cur = _tail(cur, overlap)
            size = sum(len(w) + 1 for w in cur)
        cur.append(word)
        size += len(word) + 1
    if cur:
        pieces.append(" ".join(cur))
    return pieces


def chunk_lines(lines: Iterable[str], max_chars: int = 600, overlap: int = 100) -> List[str]:
    """Group lines into ~max_chars chunks, starting a fresh chunk at record boundaries."""
    chunks: List[str] = []
    buf: List[str] = []
    size = 0
    new = 0  # lines added since last flush (so we never emit overlap-only chunks)

    def flush(carry: bool) -> None:
        nonlocal buf, size, new
        if buf and new:
            chunks.append("\n".join(buf))
        buf = _tail(buf, overlap) if carry else []
        size = sum(len(x) + 1 for x in buf)
        new = 0

    for line in lines:
        for piece in split_long(line, max_chars, overlap):
            boundary = bool(BOUNDARY_RE.match(piece))
            if buf and boundary:
                flush(carry=False)
            elif buf and size + len(piece) + 1 > max_chars:
                flush(carry=True)
            buf.append(piece)
            size += len(piece) + 1
            new += 1
    flush(carry=False)

    # drop exact duplicate chunks, keep order
    seen = set()
    unique = []
    for c in chunks:
        if c not in seen:
            seen.add(c)
            unique.append(c)
    return unique
