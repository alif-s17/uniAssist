from uniassist.ingest import chunk_lines, clean_lines, split_long


def test_clean_lines_basics():
    raw = ['text', '"Hello world"  ', '', ' ', 'x', 'Textbooks', 'Textbooks']
    assert clean_lines(raw) == ["Hello world", "Textbooks", "Textbooks"]  # short repeats kept, header dropped


def test_clean_lines_dedupes_long_duplicates():
    long = "This is a long line that appears twice in the scraped website text."
    assert clean_lines([long, long, "other line here"]) == [long, "other line here"]


def test_split_long_respects_limit():
    text = " ".join(["word"] * 400)
    parts = split_long(text, 100, 20)
    assert len(parts) > 1
    assert all(len(p) <= 100 for p in parts)


def test_chunk_size_bound_and_coverage():
    lines = [f"Sentence number {i} about admission and fees." for i in range(200)]
    chunks = chunk_lines(lines, max_chars=300, overlap=60)
    assert all(len(c) <= 300 + 60 + 1 for c in chunks)
    joined = "\n".join(chunks)
    assert all(line in joined for line in lines)  # nothing lost


def test_boundary_lines_start_new_chunk():
    lines = ["Name: A  Designation: X", "Name: B  Designation: Y", "Name: C  Designation: Z"]
    assert len(chunk_lines(lines, max_chars=1000, overlap=100)) == 3


def test_no_overlap_only_trailing_chunk():
    lines = ["a" * 50, "b" * 50, "c" * 50]
    chunks = chunk_lines(lines, max_chars=110, overlap=60)
    assert chunks[-1] != chunks[-2]
    assert "c" * 50 in chunks[-1]
