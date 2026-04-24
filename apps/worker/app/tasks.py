"""Worker tasks.

We call into the API codebase's services via a sys.path trick in the Dockerfile.
For local dev, run both apps from the monorepo root with PYTHONPATH set.
"""

from __future__ import annotations

import asyncio
import base64
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from celery.utils.log import get_task_logger

from .celery_app import celery_app

# Make the API's ``app`` package importable so we can reuse services/models.
_API_PATH = Path(__file__).resolve().parents[2] / "api"
if str(_API_PATH) not in sys.path:
    sys.path.insert(0, str(_API_PATH))

log = get_task_logger(__name__)


def _run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="linguadoc.process_uploaded_file", bind=True, max_retries=3)
def process_uploaded_file(
    self,
    *,
    document_id: str,
    user_id: str,
    source_type: str,
    raw_bytes_b64: str | None,
    s3_key: str | None,
    detected_language: str | None,
) -> dict:
    from uuid import UUID

    from app.db import db_session
    from app.logging_setup import configure_logging
    from app.models import Document
    from app.services.docx import extract_docx_pages
    from app.services.ingestion import run_ingestion
    from app.services.ocr import run_ocr_on_pdf_bytes
    from app.services.storage import get_s3
    from sqlalchemy import update

    configure_logging(os.getenv("LOG_LEVEL", "INFO"))

    async def _do() -> dict:
        if raw_bytes_b64:
            data = base64.b64decode(raw_bytes_b64)
        elif s3_key:
            from app.config import get_settings

            settings = get_settings()
            obj = get_s3().get_object(Bucket=settings.s3_bucket, Key=s3_key)
            data = obj["Body"].read()
        else:
            raise ValueError("No source bytes provided.")

        if source_type == "docx":
            pages = extract_docx_pages(data)
            ocr_cost = 0
        elif source_type == "pdf":
            ocr_result = await run_ocr_on_pdf_bytes(data)
            pages = ocr_result.pages
            ocr_cost = ocr_result.cost_cents
        else:
            raise ValueError(f"Unsupported source_type: {source_type}")

        async with db_session() as db:
            await db.execute(
                update(Document)
                .where(Document.id == UUID(document_id))
                .values(ocr_cost_cents=ocr_cost, is_scanned=(source_type == "pdf"))
            )
            await run_ingestion(
                db,
                document_id=UUID(document_id),
                user_id=UUID(user_id),
                pages=pages,
                force_language=detected_language,
            )
        return {"document_id": document_id, "pages": len(pages)}

    try:
        return _run(_do())
    except Exception as exc:
        log.exception("process_uploaded_file failed: %s", exc)
        raise self.retry(exc=exc, countdown=min(60, 5 * (self.request.retries + 1))) from exc


@celery_app.task(name="linguadoc.purge_ephemeral_documents")
def purge_ephemeral_documents() -> dict:
    from uuid import UUID

    from app.db import db_session
    from app.models import Document
    from app.services import qdrant_client as qd
    from app.services.storage import delete_document_key
    from sqlalchemy import select

    async def _do() -> dict:
        deleted = 0
        async with db_session() as db:
            now = datetime.now(timezone.utc)
            stmt = (
                select(Document)
                .where(Document.is_saved == False)  # noqa: E712
                .where(Document.purge_after != None)  # noqa: E711
                .where(Document.purge_after < now)
                .limit(200)
            )
            docs = (await db.execute(stmt)).scalars().all()
            for doc in docs:
                # Saga: Qdrant first, then S3, then DB. If any fails we abort this doc
                # and try again next tick; compensation is unnecessary because failed
                # cleanup just leaves the doc to be retried.
                try:
                    await qd.delete_document(user_id=UUID(str(doc.user_id)), document_id=doc.id)
                    if doc.file_s3_key:
                        delete_document_key(doc.file_s3_key)
                    await db.delete(doc)
                    deleted += 1
                except Exception as exc:  # pragma: no cover
                    log.warning("purge.doc_failed document_id=%s err=%s", doc.id, exc)
        return {"deleted": deleted}

    return _run(_do())


@celery_app.task(name="linguadoc.run_nightly_eval")
def run_nightly_eval() -> dict:
    """Nightly LLM regression eval.

    The eval set lives in ``apps/api/evals/goldens`` (JSON files). We run each
    question against the full pipeline and score faithfulness with an
    LLM-as-judge; metrics are sent to Langfuse as ``eval.*`` traces.
    """
    from app.services.eval import run_eval_suite  # type: ignore

    async def _do() -> dict:
        return await run_eval_suite()

    try:
        return _run(_do())
    except Exception as exc:  # pragma: no cover
        log.warning("nightly eval skipped: %s", exc)
        return {"ok": False, "error": str(exc)}
