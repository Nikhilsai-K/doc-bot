"""End-to-end ingestion pipeline: chunk → embed → upsert to Qdrant + Postgres."""

from __future__ import annotations

import uuid
from uuid import UUID

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..logging_setup import get_logger
from ..models import Document, DocumentChunk
from . import qdrant_client as qd
from .chunking import chunk_pages
from .embeddings import get_voyage_client
from .language import detect_language_with_fallback

log = get_logger(__name__)


async def run_ingestion(
    db: AsyncSession,
    *,
    document_id: UUID,
    user_id: UUID,
    pages: list[tuple[int, str]],
    force_language: str | None = None,
) -> None:
    settings = get_settings()

    full_text = "\n\n".join(p[1] for p in pages)
    language = force_language or await detect_language_with_fallback(full_text)

    chunks = chunk_pages(
        pages,
        target_tokens=settings.chunk_target_tokens,
        overlap_tokens=settings.chunk_overlap_tokens,
    )
    if not chunks:
        log.warning("ingestion.no_chunks", document_id=str(document_id))
        await db.execute(
            update(Document).where(Document.id == document_id).values(status="failed")
        )
        return

    voyage = get_voyage_client()
    vectors = await voyage.embed_documents([c.text for c in chunks])

    await qd.ensure_collection()
    points: list[tuple[UUID, list[float], int, int]] = []
    chunk_rows: list[DocumentChunk] = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        point_id = uuid.uuid4()
        points.append((point_id, vector, chunk.page, chunk.paragraph))
        chunk_rows.append(
            DocumentChunk(
                document_id=document_id,
                page=chunk.page,
                paragraph=chunk.paragraph,
                char_start=chunk.char_start,
                char_end=chunk.char_end,
                text=chunk.text,
                qdrant_point_id=point_id,
            )
        )

    await qd.upsert_chunks(
        user_id=user_id,
        document_id=document_id,
        language=language,
        points=points,
    )

    db.add_all(chunk_rows)
    await db.flush()
    # Populate tsvector — best-effort multilingual ('simple' regconfig works for CJK).
    await db.execute(
        update(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .values(text_tsv=func.to_tsvector("simple", DocumentChunk.text))
    )

    await db.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(
            status="ready",
            source_language=language,
            page_count=len(pages),
            char_count=len(full_text),
            parsed_text=full_text,
            parsed_text_tsv=func.to_tsvector("simple", full_text),
        )
    )
    log.info(
        "ingestion.complete",
        document_id=str(document_id),
        chunks=len(chunk_rows),
        language=language,
    )
