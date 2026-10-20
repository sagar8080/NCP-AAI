from labs_common.testing import load_target
lab = load_target(__file__)

import pytest

from labs_common.llm import HashEmbedder

TEXT = ("Alpha beta gamma delta. " * 30).strip()


# ---------------------------------------------------------------- TODO 1: fixed windows
def test_fixed_windows_respect_size_and_overlap():
    chunks = lab.fixed_chunks(TEXT, size=100, overlap=25)
    assert all(len(c.text) <= 100 for c in chunks)
    for a, b in zip(chunks, chunks[1:]):
        assert b.start - a.start == 75                    # step = size - overlap
        assert a.text[-25:] == b.text[:25]                # the overlap really is shared text
    assert chunks[-1].start + len(chunks[-1].text) == len(TEXT)   # nothing dropped at the end


def test_fixed_rejects_overlap_not_smaller_than_size():
    with pytest.raises(ValueError):
        lab.fixed_chunks(TEXT, size=50, overlap=50)


# ---------------------------------------------------------------- TODO 2-3: recursive
def test_recursive_never_cuts_words_and_respects_size():
    words = set(TEXT.replace(".", " ").split())
    chunks = lab.recursive_chunks(TEXT, size=90, overlap=20)
    assert len(chunks) > 3
    for c in chunks:
        assert len(c.text) <= 90
        assert set(c.text.replace(".", " ").split()) <= words, c.text   # only whole words


def test_recursive_keeps_paragraphs_whole_when_they_fit():
    doc = "First paragraph about billing.\n\nSecond paragraph about refunds.\n\nThird about limits."
    chunks = lab.recursive_chunks(doc, size=40, overlap=0)
    assert [c.text for c in chunks] == ["First paragraph about billing.",
                                       "Second paragraph about refunds.",
                                       "Third about limits."]


def test_recursive_overlap_is_made_of_whole_pieces():
    doc = "One two three four five six seven eight nine ten eleven twelve"
    chunks = lab.recursive_chunks(doc, size=25, overlap=10)
    for a, b in zip(chunks, chunks[1:]):
        # the next chunk starts with a whole word that ended the previous chunk
        assert b.text.split()[0] in a.text.split()


# ---------------------------------------------------------------- TODO 4: structure-aware
def test_structure_chunks_never_cross_headings_and_carry_breadcrumbs():
    chunks = lab.structure_chunks(lab.HANDBOOK, size=160)
    for c in chunks:
        assert c.text.startswith(" > ".join(c.heading_path))
        assert "##" not in c.text                           # no chunk swallowed a second heading
    enterprise = [c for c in chunks if c.heading_path[-1] == "Enterprise plan"]
    assert any("60 days" in c.text for c in enterprise)
    assert not any("14 days" in c.text for c in enterprise)  # Starter facts stay in Starter


def test_structure_keeps_small_table_atomic():
    chunks = lab.structure_chunks(lab.HANDBOOK, size=400)
    tables = [c for c in chunks if c.kind == "table"]
    assert len(tables) == 1
    for row in ("| Starter | 60 | 100 |", "| Pro | 600 | 1000 |", "| Enterprise | 6000 | 10000 |"):
        assert row in tables[0].text


def test_structure_splits_big_table_by_rows_and_repeats_header():
    chunks = lab.structure_chunks(lab.HANDBOOK, size=110)
    tables = [c for c in chunks if c.kind == "table"]
    assert len(tables) >= 2
    for t in tables:
        assert "| Plan | Requests per minute | Burst |" in t.text      # every part self-describing
    rows = "\n".join(t.text for t in tables)
    assert rows.count("| Enterprise | 6000 | 10000 |") == 1          # no row lost or duplicated


# ---------------------------------------------------------------- TODO 5: evaluation
def test_hit_rate_counts_only_chunks_holding_all_facts():
    chunks = [lab.Chunk("refund window is 60 days", "d", 0),
              lab.Chunk("Enterprise plan refund window", "d", 1)]
    cases = [("enterprise refund window", ["Enterprise", "60 days"])]
    assert lab.evaluate_hit_rate(chunks, cases, HashEmbedder(), k=2) == 0.0   # facts split across chunks
    joined = [lab.Chunk("Enterprise plan: refund window is 60 days", "d", 0)]
    assert lab.evaluate_hit_rate(joined, cases, HashEmbedder(), k=1) == 1.0


def test_structure_aware_beats_fixed_on_the_handbook():
    rates = lab.compare(HashEmbedder())
    assert rates["structure"] > rates["fixed"]
    assert rates["structure"] >= rates["recursive"]
    assert rates["structure"] == 1.0
