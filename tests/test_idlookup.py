from uniassist.idlookup import extract_records, find_ids, format_match, lookup, parse_ranges

ONE_LINE = (
    "Faculty: Dr. A B    Initial: AB  Room: 419 (D)  Phone: +8801000000001  Email: ab@x.edu  "
    "Student ID Range(s): 0112520201-0112520300  Student IDs: from 0112520201 to 0112520300  "
    "Student ID Range(s): 0112510001-0112510077"
)
BLOCK = [
    "Advisor Name: Prof. C D",
    "Email: cd@x.edu",
    "Phone: 01713123572",
    "Student ID Ranges:",
    "021162001-021162049",
    "021221038-021221072",
    "---",
    "Advisor Name: E F",
    "Student ID Ranges:",
    "021230001-021230060",
]


def test_find_ids_keeps_leading_zeros_and_ignores_long_numbers():
    assert find_ids("my id is 0112520250 ok") == ["0112520250"]
    assert find_ids("call +8801580117550") == []  # 13 digits: a phone number, not an ID


def test_parse_ranges_dedupes_and_handles_from_to():
    assert parse_ranges("0112520201-0112520300 from 0112520201 to 0112520300") == [("0112520201", "0112520300")]


def test_suspicious_ranges_are_rejected():
    assert parse_ranges("012192001-021192051") == []  # real typo: spans 9 million IDs
    assert parse_ranges("12192001-021192051") == []  # mismatched digit counts
    assert parse_ranges("0112520300-0112520201") == []  # reversed


def test_one_line_format():
    recs = extract_records([ONE_LINE])
    assert len(recs) == 1
    r = recs[0]
    assert (r["role"], r["name"], r["initial"], r["room"], r["email"]) == ("Faculty", "Dr. A B", "AB", "419 (D)", "ab@x.edu")
    assert len(r["ranges"]) == 2


def test_block_format_and_separator():
    recs = extract_records(BLOCK)
    assert [r["name"] for r in recs] == ["Prof. C D", "E F"]
    assert len(recs[0]["ranges"]) == 2 and recs[0]["email"] == "cd@x.edu"


def test_non_mentor_lines_are_ignored():
    assert extract_records(["Name: Prof. X  Designation: Dean", "Tuition is 100000 to 200000"]) == []


def test_lookup_and_digit_length_guard():
    recs = extract_records([ONE_LINE] + BLOCK)
    assert lookup(recs, "0112520250")[0]["name"] == "Dr. A B"
    assert lookup(recs, "0112510030")[0]["name"] == "Dr. A B"  # second range of the same record
    assert lookup(recs, "021162030")[0]["name"] == "Prof. C D"
    assert lookup(recs, "112520250") == []  # same number, wrong width
    assert lookup(recs, "0999999999") == []
    assert lookup(recs, "abc") == []


def test_format_match():
    rec = extract_records([ONE_LINE])[0]
    text = format_match("0112520250", rec)
    assert "Dr. A B" in text and "ab@x.edu" in text and "AB" in text
