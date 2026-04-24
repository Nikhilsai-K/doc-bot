from __future__ import annotations

from app.services.chunking import chunk_pages, split_paragraphs


def test_split_paragraphs_basic():
    text = "Para one.\n\nPara two.\n\nPara three."
    parts = split_paragraphs(text)
    assert [p[2] for p in parts] == ["Para one.", "Para two.", "Para three."]


def test_chunk_pages_preserves_page_coordinates(sample_pages):
    chunks = chunk_pages(sample_pages, target_tokens=50, overlap_tokens=10)
    assert len(chunks) >= 2
    assert all(c.page in (1, 2) for c in chunks)
    for c in chunks:
        assert c.char_start <= c.char_end
        assert c.paragraph >= 0


def test_chunk_pages_japanese():
    jp = "これは最初の段落です。\n\n二番目の段落もあります。\n\n三番目はこれです。"
    chunks = chunk_pages([(1, jp)], target_tokens=20, overlap_tokens=5)
    assert chunks
    assert any("段落" in c.text for c in chunks)


def test_chunk_pages_long_paragraph_is_split():
    long = "Word " * 500
    chunks = chunk_pages([(1, long)], target_tokens=100, overlap_tokens=20)
    assert len(chunks) >= 2
