"""FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import __version__
from .config import get_settings
from .logging_setup import configure_logging, get_logger
from .routers import billing, chat, documents, health, usage, webhooks
from .services.qdrant_client import ensure_collection

settings = get_settings()
configure_logging(settings.log_level)
log = get_logger("api")

if settings.sentry_dsn:
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        traces_sample_rate=0.1,
        environment=settings.environment,
        send_default_pii=False,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await ensure_collection()
    except Exception as exc:  # pragma: no cover
        log.warning("qdrant.ensure_failed", error=str(exc))
    yield


app = FastAPI(
    title="LinguaDoc API",
    version=__version__,
    description="Multilingual document chat backend.",
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^chrome-extension://[a-z0-9]+$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Trace-Id"],
)


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"code": "internal_error", "message": "Something went wrong on our end."},
    )


app.include_router(health.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(usage.router)
app.include_router(billing.router)
app.include_router(webhooks.router)
