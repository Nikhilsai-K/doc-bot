"""Usage snapshot for the dashboard."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..config import get_settings
from ..db import get_db
from ..models import UsageLedger, User
from ..schemas import UsageSnapshot

router = APIRouter(prefix="/v1/usage", tags=["usage"])


@router.get("/current", response_model=UsageSnapshot)
async def current_usage(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UsageSnapshot:
    settings = get_settings()
    today = date.today()
    stmt = select(UsageLedger).where(UsageLedger.user_id == user.id, UsageLedger.date == today)
    row = (await db.execute(stmt)).scalar_one_or_none()
    documents_limit = (
        settings.pro_daily_document_limit
        if user.plan in ("pro", "teams")
        else settings.free_daily_document_limit
    )
    ocr_limit = 9_999_999 if user.plan in ("pro", "teams") else settings.free_ocr_page_limit
    return UsageSnapshot(
        date=today.isoformat(),
        plan=user.plan,  # type: ignore[arg-type]
        documents_processed=row.documents_processed if row else 0,
        documents_limit=documents_limit,
        ocr_pages=row.ocr_pages if row else 0,
        ocr_pages_limit=ocr_limit,
        llm_tokens_in=row.llm_tokens_in if row else 0,
        llm_tokens_out=row.llm_tokens_out if row else 0,
    )
