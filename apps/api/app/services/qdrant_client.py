"""Qdrant client wrapper with multi-tenant payload filtering.

One collection (``linguadoc_chunks``); tenant isolation enforced via payload
filter ``user_id`` plus ``document_id`` on every query.
"""

from __future__ import annotations

from functools import lru_cache
from uuid import UUID

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from ..config import get_settings

# voyage-3 returns 1024-dim vectors.
VECTOR_SIZE = 1024


@lru_cache(maxsize=1)
def get_client() -> AsyncQdrantClient:
    settings = get_settings()
    return AsyncQdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None,
        prefer_grpc=False,
    )


async def ensure_collection() -> None:
    settings = get_settings()
    client = get_client()
    collections = await client.get_collections()
    names = {c.name for c in collections.collections}
    if settings.qdrant_collection not in names:
        await client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )
        # Payload indexes for efficient filtered search.
        for field in ("user_id", "document_id", "language"):
            await client.create_payload_index(
                collection_name=settings.qdrant_collection,
                field_name=field,
                field_schema="keyword",
            )


async def upsert_chunks(
    *,
    user_id: UUID,
    document_id: UUID,
    language: str | None,
    points: list[tuple[UUID, list[float], int, int]],
) -> None:
    """Points: list of (point_id, vector, page, paragraph)."""
    settings = get_settings()
    client = get_client()
    structs = [
        PointStruct(
            id=str(pid),
            vector=vector,
            payload={
                "user_id": str(user_id),
                "document_id": str(document_id),
                "language": language or "unknown",
                "page": page,
                "paragraph": paragraph,
            },
        )
        for (pid, vector, page, paragraph) in points
    ]
    await client.upsert(collection_name=settings.qdrant_collection, points=structs, wait=True)


async def search(
    *,
    user_id: UUID,
    document_id: UUID,
    query_vector: list[float],
    top_k: int = 20,
) -> list[tuple[UUID, float]]:
    settings = get_settings()
    client = get_client()
    results = await client.search(
        collection_name=settings.qdrant_collection,
        query_vector=query_vector,
        query_filter=Filter(
            must=[
                FieldCondition(key="user_id", match=MatchValue(value=str(user_id))),
                FieldCondition(key="document_id", match=MatchValue(value=str(document_id))),
            ]
        ),
        limit=top_k,
        with_payload=False,
    )
    return [(UUID(str(r.id)), float(r.score)) for r in results]


async def delete_document(*, user_id: UUID, document_id: UUID) -> None:
    settings = get_settings()
    client = get_client()
    await client.delete(
        collection_name=settings.qdrant_collection,
        points_selector=Filter(
            must=[
                FieldCondition(key="user_id", match=MatchValue(value=str(user_id))),
                FieldCondition(key="document_id", match=MatchValue(value=str(document_id))),
            ]
        ),
        wait=True,
    )
