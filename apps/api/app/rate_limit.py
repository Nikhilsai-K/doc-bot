"""Per-user daily rate limiting on top of Redis + persistent ``usage_ledger``.

Redis holds a fast counter keyed on user+date with TTL 36h. Postgres is the
source of truth written on every successful increment (fire-and-forget in a
background task by the caller).
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

import redis.asyncio as redis_asyncio
from fastapi import HTTPException, status
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .models import UsageLedger

settings = get_settings()

_redis: redis_asyncio.Redis | None = None


def get_redis() -> redis_asyncio.Redis:
    global _redis
    if _redis is None:
        _redis = redis_asyncio.from_url(settings.redis_url, decode_responses=True)
    return _redis


def _daily_key(user_id: UUID, metric: str, day: date | None = None) -> str:
    day = day or date.today()
    return f"ll:usage:{day.isoformat()}:{user_id}:{metric}"


async def check_document_limit(user_id: UUID, plan: str) -> int:
    r = get_redis()
    key = _daily_key(user_id, "documents")
    current = int(await r.get(key) or 0)
    limit = settings.pro_daily_document_limit if plan in ("pro", "teams") else settings.free_daily_document_limit
    if current >= limit:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": "daily_limit_reached", "message": f"Daily document limit reached ({limit})."},
        )
    return limit


async def increment_document_count(db: AsyncSession, user_id: UUID) -> None:
    r = get_redis()
    key = _daily_key(user_id, "documents")
    async with r.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, 60 * 60 * 36)
        await pipe.execute()

    stmt = (
        insert(UsageLedger)
        .values(user_id=user_id, date=date.today(), documents_processed=1)
        .on_conflict_do_update(
            index_elements=["user_id", "date"],
            set_={"documents_processed": UsageLedger.documents_processed + 1},
        )
    )
    await db.execute(stmt)


async def increment_tokens(db: AsyncSession, user_id: UUID, tokens_in: int, tokens_out: int) -> None:
    stmt = (
        insert(UsageLedger)
        .values(
            user_id=user_id,
            date=date.today(),
            llm_tokens_in=tokens_in,
            llm_tokens_out=tokens_out,
        )
        .on_conflict_do_update(
            index_elements=["user_id", "date"],
            set_={
                "llm_tokens_in": UsageLedger.llm_tokens_in + tokens_in,
                "llm_tokens_out": UsageLedger.llm_tokens_out + tokens_out,
            },
        )
    )
    await db.execute(stmt)


async def increment_ocr_pages(db: AsyncSession, user_id: UUID, pages: int) -> None:
    stmt = (
        insert(UsageLedger)
        .values(user_id=user_id, date=date.today(), ocr_pages=pages)
        .on_conflict_do_update(
            index_elements=["user_id", "date"],
            set_={"ocr_pages": UsageLedger.ocr_pages + pages},
        )
    )
    await db.execute(stmt)


async def ip_spike_arrest(ip: str, limit: int = 200, window_seconds: int = 60) -> None:
    """Coarse per-IP spike arrest on chat+ingest endpoints."""
    r = get_redis()
    key = f"ll:ip:{ip}"
    async with r.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, window_seconds)
        count, _ = await pipe.execute()
    if int(count) > limit:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": "ip_rate_limited", "message": "Too many requests from this IP."},
        )
