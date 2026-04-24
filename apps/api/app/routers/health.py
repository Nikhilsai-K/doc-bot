"""Health + readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text

from .. import __version__
from ..db import SessionLocal
from ..rate_limit import get_redis
from ..schemas import HealthResponse

router = APIRouter()


@router.get("/v1/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    checks: dict[str, str] = {}
    overall = "ok"

    try:
        async with SessionLocal() as s:
            await s.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as exc:  # pragma: no cover
        checks["postgres"] = f"down: {exc.__class__.__name__}"
        overall = "degraded"

    try:
        r = get_redis()
        await r.ping()
        checks["redis"] = "ok"
    except Exception as exc:  # pragma: no cover
        checks["redis"] = f"down: {exc.__class__.__name__}"
        overall = "degraded"

    return HealthResponse(status=overall, version=__version__, checks=checks)  # type: ignore[arg-type]
