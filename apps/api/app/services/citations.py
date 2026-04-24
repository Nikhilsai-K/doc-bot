"""Helpers to validate and resolve citations against real document chunks."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import DocumentChunk


async def validate_citations(
    db: AsyncSession, document_id: UUID, citations: list[dict]
) -> list[dict]:
    """Keep only citations whose chunk_id resolves to a real chunk of this document."""
    if not citations:
        return []
    ids: list[UUID] = []
    for c in citations:
        try:
            ids.append(UUID(str(c.get("chunk_id"))))
        except (TypeError, ValueError):
            continue
    if not ids:
        return []
    stmt = select(DocumentChunk.id, DocumentChunk.page, DocumentChunk.paragraph).where(
        DocumentChunk.document_id == document_id, DocumentChunk.id.in_(ids)
    )
    rows = (await db.execute(stmt)).all()
    valid_ids = {row[0] for row in rows}
    out: list[dict] = []
    for c in citations:
        try:
            cid = UUID(str(c.get("chunk_id")))
        except (TypeError, ValueError):
            continue
        if cid in valid_ids:
            out.append(
                {
                    "chunk_id": str(cid),
                    "page": int(c.get("page", 0)),
                    "paragraph": int(c.get("paragraph", 0)),
                    "quoted_text": (c.get("quoted_text") or "")[:400],
                }
            )
    return out
