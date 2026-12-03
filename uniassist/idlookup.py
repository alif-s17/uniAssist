"""Deterministic student-ID -> mentor/advisor lookup.

Small language models are bad at numeric range checks, so this is done with plain
code. Ranges are parsed once at ingest time and stored in ``ids.json``.

Two corpus layouts are supported:

1. One line:  ``Faculty: Name  Initial: AB  Room: 12  Email: a@b.c  Student ID Range(s): 0112520201-0112520300``
2. Block::

       Advisor Name: Name
       Email: a@b.c
       Student ID Ranges:
       021162001-021162049
       021221038-021221072
       ---
"""
from __future__ import annotations

import logging
import re
from typing import Dict, Iterable, List, Optional, Tuple

logger = logging.getLogger(__name__)

ID_MIN, ID_MAX = 6, 12
MAX_RANGE_SPAN = 2000  # real ranges are a few hundred IDs; larger spans are almost surely typos
ID_RE = re.compile(rf"(?<!\d)(\d{{{ID_MIN},{ID_MAX}}})(?!\d)")
RANGE_RE = re.compile(rf"(?<!\d)(\d{{{ID_MIN},{ID_MAX}}})\s*(?:[–—-]|\bto\b)\s*(\d{{{ID_MIN},{ID_MAX}}})(?!\d)", re.I)
BARE_RANGE_RE = re.compile(rf"^\s*\d{{{ID_MIN},{ID_MAX}}}\s*[–—-]\s*\d{{{ID_MIN},{ID_MAX}}}\s*$")

LABEL_RE = re.compile(r"\b(Faculty|(?:Mentor|Advisor)(?:\s+Name)?)\s*:\s*", re.I)
NAME_STOP_RE = re.compile(
    r"\s{2,}|\s+(?:Initial|Room|Phone|Email|Designation|Student|Faculty|Mentor|Advisor|Membership)\b|[|;]|$",
    re.I,
)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
INITIAL_RE = re.compile(r"Initial\s*:\s*(\S+)", re.I)
ROOM_RE = re.compile(r"Room\s*:\s*(.+?)(?=\s{2,}|\s+(?:Phone|Email|Student)\b|$)", re.I)
FIELD_LINE_RE = re.compile(r"^(Email|Phone|Room|Initial)\s*:", re.I)
SEPARATOR_RE = re.compile(r"^[-_=*\s]{3,}$")


def find_ids(text: str) -> List[str]:
    """All 6-12 digit numbers in ``text`` (as strings, so leading zeros survive)."""
    return ID_RE.findall(text or "")


def parse_ranges(text: str) -> List[Tuple[str, str]]:
    """Parse ``a-b`` / ``from a to b`` ranges, kept as *strings* so leading zeros survive.

    A range is accepted only if both ends have the same number of digits, lo <= hi and
    the span is at most ``MAX_RANGE_SPAN``. Real-world data contains typos such as
    ``012192001-021192051`` which would otherwise swallow millions of unrelated IDs;
    rejected ranges are logged so the data can be fixed.
    """
    out: List[Tuple[str, str]] = []
    for a, b in RANGE_RE.findall(text):
        if (a, b) in out:
            continue
        if len(a) == len(b) and 0 <= int(b) - int(a) < MAX_RANGE_SPAN:
            out.append((a, b))
        else:
            logger.warning("Ignoring suspicious ID range %s-%s (check the source data)", a, b)
    return out


def _role(label: str) -> str:
    return label.split()[0].capitalize()


def _new_record(role: str, seg: str) -> Dict:
    m = NAME_STOP_RE.search(seg)
    name = seg[: m.start()].strip(" ,-:") if m else seg.strip()
    rec = {"role": role, "name": name, "ranges": [], "initial": "", "room": "", "email": ""}
    _absorb(rec, seg)
    return rec


def _absorb(rec: Dict, text: str) -> None:
    for r in parse_ranges(text):
        if list(r) not in rec["ranges"]:
            rec["ranges"].append(list(r))
    if not rec["email"] and (m := EMAIL_RE.search(text)):
        rec["email"] = m.group(0)
    if not rec["initial"] and (m := INITIAL_RE.search(text)):
        rec["initial"] = m.group(1)
    if not rec["room"] and (m := ROOM_RE.search(text)):
        rec["room"] = m.group(1).strip()


def extract_records(lines: Iterable[str]) -> List[Dict]:
    """Parse mentor/advisor records (with ID ranges) out of cleaned corpus lines."""
    records: List[Dict] = []
    current: Optional[Dict] = None

    def close() -> None:
        nonlocal current
        if current and current["ranges"] and current["name"]:
            records.append(current)
        current = None

    for line in lines:
        if SEPARATOR_RE.match(line):
            close()
            continue
        matches = list(LABEL_RE.finditer(line))
        if matches:
            for i, m in enumerate(matches):
                end = matches[i + 1].start() if i + 1 < len(matches) else len(line)
                close()
                current = _new_record(_role(m.group(1)), line[m.end():end])
            continue
        if current is not None:
            if BARE_RANGE_RE.match(line) or FIELD_LINE_RE.match(line) or "student id" in line.lower():
                _absorb(current, line)
    close()
    return records


def lookup(records: List[Dict], student_id: str) -> List[Dict]:
    """Records whose ID range contains ``student_id`` (same digit length, numeric bounds)."""
    if not student_id.isdigit():
        return []
    sid = int(student_id)
    return [
        r
        for r in records
        if any(len(lo) == len(student_id) and int(lo) <= sid <= int(hi) for lo, hi in r["ranges"])
    ]


def format_match(student_id: str, rec: Dict) -> str:
    text = f"Student ID {student_id} is assigned to {rec['role']} {rec['name']}"
    extras = []
    if rec.get("initial"):
        extras.append(f"initial {rec['initial']}")
    if rec.get("room"):
        extras.append(f"room {rec['room']}")
    if rec.get("email"):
        extras.append(f"email {rec['email']}")
    if extras:
        text += " (" + ", ".join(extras) + ")"
    return text + "."
