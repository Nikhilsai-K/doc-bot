"""Paragraph-aware chunking with overlap.

Tokens are approximated as ~4 chars for Latin text and ~1.5 chars for CJK text.
We keep ``(page, paragraph, char_start, char_end)`` on every chunk so citations
can be resolved back to the original document coordinates.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    page: int
    paragraph: int
    char_start: int
    char_end: int
    text: str


_PARAGRAPH_SPLIT = re.compile(r"(?:\r?\n\s*){2,}|(?<=[。．.!?!？])\s+")


def _approx_tokens(s: str) -> int:
    # Mix of CJK + latin handled crudely but good enough for chunk sizing.
    cjk = sum(1 for ch in s if "　" <= ch <= "鿿" or "가" <= ch <= "힯")
    other = len(s) - cjk
    return int(cjk / 1.5 + other / 4) + 1


def split_paragraphs(page_text: str) -> list[tuple[int, int, str]]:
    """Return (char_start, char_end, text) per paragraph within a page."""
    out: list[tuple[int, int, str]] = []
    pos = 0
    for match in _PARAGRAPH_SPLIT.finditer(page_text):
        end = match.start()
        segment = page_text[pos:end].strip()
        if segment:
            seg_start = pos + (page_text[pos:end].find(segment.split()[0] if segment.split() else segment))
            seg_start = max(pos, seg_start)
            out.append((seg_start, seg_start + len(segment), segment))
        pos = match.end()
    tail = page_text[pos:].strip()
    if tail:
        tail_start = pos + page_text[pos:].find(tail[:1])
        tail_start = max(pos, tail_start)
        out.append((tail_start, tail_start + len(tail), tail))
    return out


def chunk_pages(
    pages: list[tuple[int, str]],
    *,
    target_tokens: int = 400,
    overlap_tokens: int = 60,
) -> list[Chunk]:
    """Chunk a list of (page_number, page_text) tuples.

    Chunks do not cross page boundaries so citations remain precise. Within a
    page we merge paragraphs until we approach ``target_tokens``; if a paragraph
    is itself larger than target_tokens we split it on sentence-ish boundaries.
    """
    chunks: list[Chunk] = []
    for page_num, page_text in pages:
        paragraphs = split_paragraphs(page_text)
        buf: list[tuple[int, int, str, int]] = []  # (para_idx, char_start, text, tokens)
        buf_tokens = 0

        def flush(page_num: int = page_num) -> None:  # bind to current iteration
            nonlocal buf, buf_tokens
            if not buf:
                return
            para_idx = buf[0][0]
            char_start = buf[0][1]
            text = "\n\n".join(b[2] for b in buf)
            char_end = char_start + len(text)
            chunks.append(
                Chunk(
                    page=page_num,
                    paragraph=para_idx,
                    char_start=char_start,
                    char_end=char_end,
                    text=text,
                )
            )
            buf = []
            buf_tokens = 0

        for idx, (c_start, _c_end, ptext) in enumerate(paragraphs):
            tokens = _approx_tokens(ptext)
            if tokens > target_tokens:
                flush()
                # hard-split long paragraph. Prefer sentence breaks; fall back to word breaks
                # so we never produce a single oversized chunk.
                sentences = re.split(r"(?<=[。．.!?!？])\s+", ptext)
                if len(sentences) < 2:
                    words = ptext.split()
                    approx_words_per_chunk = max(1, target_tokens * 3 // 4)
                    sentences = [
                        " ".join(words[i : i + approx_words_per_chunk])
                        for i in range(0, len(words), approx_words_per_chunk)
                    ] or [ptext]
                s_buf: list[str] = []
                s_tokens = 0
                s_start = c_start
                for sent in sentences:
                    st = _approx_tokens(sent)
                    if s_buf and s_tokens + st > target_tokens:
                        text = " ".join(s_buf)
                        chunks.append(
                            Chunk(
                                page=page_num,
                                paragraph=idx,
                                char_start=s_start,
                                char_end=s_start + len(text),
                                text=text,
                            )
                        )
                        # overlap
                        overlap_text = text[-max(0, overlap_tokens * 4) :]
                        s_buf = [overlap_text, sent]
                        s_tokens = _approx_tokens(overlap_text) + st
                        s_start += len(text) - len(overlap_text)
                    else:
                        s_buf.append(sent)
                        s_tokens += st
                if s_buf:
                    text = " ".join(s_buf)
                    chunks.append(
                        Chunk(
                            page=page_num,
                            paragraph=idx,
                            char_start=s_start,
                            char_end=s_start + len(text),
                            text=text,
                        )
                    )
                continue

            if buf_tokens + tokens > target_tokens:
                flush()
            buf.append((idx, c_start, ptext, tokens))
            buf_tokens += tokens

        flush()

    return chunks
