"""Hybrid retrieval: Postgres BM25 + Qdrant vector search, fused by RRF, then Cohere rerank."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

from ..config import get_settings
from ..models import DocumentChunk
from . import qdrant_client as qd
from .embeddings import get_voyage_client

_COHERE_URL = "https://api.cohere.com/v1/rerank"


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: UUID
    page: int
    paragraph: int
    text: str
    score: float


async def _bm25_search(
    db: AsyncSession, document_id: UUID, query: str, top_k: int
) -> list[tuple[UUID, float]]:
    """Postgres websearch_to_tsquery on text_tsv."""
    sql = select(
        DocumentChunk.id,
        # ts_rank for a rough BM25-ish score; normalized 0..1-ish.
    ).where(DocumentChunk.document_id == document_id)
    # Build a raw expression for the ts_rank score + where clause.
    from sqlalchemy import func, literal, text

    tsq = func.websearch_to_tsquery("simple", literal(query))
    stmt = (
        select(DocumentChunk.id, func.ts_rank(DocumentChunk.text_tsv, tsq).label("rank"))
        .where(DocumentChunk.document_id == document_id)
        .where(text("text_tsv @@ websearch_to_tsquery('simple', :q)"))
        .order_by(text("rank DESC"))
        .limit(top_k)
    )
    stmt = stmt.params(q=query)
    result = await db.execute(stmt)
    return [(row[0], float(row[1])) for row in result.all()]


def _reciprocal_rank_fusion(
    lists: list[list[tuple[UUID, float]]], k: int = 60, top_k: int = 20
) -> list[UUID]:
    scores: dict[UUID, float] = {}
    for ranked in lists:
        for rank, (doc_id, _score) in enumerate(ranked):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank + 1)
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [doc_id for doc_id, _ in ranked[:top_k]]


@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=0.5, max=4))
async def _cohere_rerank(query: str, documents: list[str], top_n: int) -> list[tuple[int, float]]:
    settings = get_settings()
    if not settings.cohere_api_key or settings.cohere_api_key == "changeme":
        # Graceful no-op: return identity ranking.
        return [(i, 0.0) for i in range(min(top_n, len(documents)))]
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            _COHERE_URL,
            headers={"Authorization": f"Bearer {settings.cohere_api_key}"},
            json={
                "model": settings.cohere_rerank_model,
                "query": query,
                "documents": documents,
                "top_n": min(top_n, len(documents)),
            },
        )
        resp.raise_for_status()
        data = resp.json()
    return [(int(r["index"]), float(r["relevance_score"])) for r in data["results"]]


async def retrieve(
    db: AsyncSession,
    *,
    user_id: UUID,
    document_id: UUID,
    query_text: str,
    hypothetical_answer: str,
    top_k: int = 8,
) -> list[RetrievedChunk]:
    """Run hybrid retrieval → rerank → return top_k chunks."""
    voyage = get_voyage_client()
    query_vec = await voyage.embed_query(hypothetical_answer)

    bm25 = await _bm25_search(db, document_id, query_text, top_k=20)
    vector = await qd.search(user_id=user_id, document_id=document_id, query_vector=query_vec, top_k=20)

    candidate_ids = _reciprocal_rank_fusion([bm25, vector], top_k=20)
    if not candidate_ids:
        return []

    stmt = select(DocumentChunk).where(DocumentChunk.id.in_(candidate_ids))
    rows = (await db.execute(stmt)).scalars().all()
    # Preserve fusion order
    by_id = {c.id: c for c in rows}
    ordered = [by_id[i] for i in candidate_ids if i in by_id]

    ranked = await _cohere_rerank(query_text, [c.text for c in ordered], top_n=top_k)
    return [
        RetrievedChunk(
            chunk_id=ordered[idx].id,
            page=ordered[idx].page,
            paragraph=ordered[idx].paragraph,
            text=ordered[idx].text,
            score=score,
        )
        for idx, score in ranked
    ]
