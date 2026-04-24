"""Extract text from .docx uploads, grouping by pseudo-page (every ~40 paragraphs)."""

from __future__ import annotations

import io

from docx import Document as DocxDocument

PARAGRAPHS_PER_PAGE = 40


def extract_docx_pages(data: bytes) -> list[tuple[int, str]]:
    doc = DocxDocument(io.BytesIO(data))
    paras: list[str] = []
    for p in doc.paragraphs:
        if p.text.strip():
            paras.append(p.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if p.text.strip():
                        paras.append(p.text)

    pages: list[tuple[int, str]] = []
    for i in range(0, max(len(paras), 1), PARAGRAPHS_PER_PAGE):
        pages.append((i // PARAGRAPHS_PER_PAGE + 1, "\n\n".join(paras[i : i + PARAGRAPHS_PER_PAGE])))
    return pages or [(1, "")]
