"""Document ingest / read / save / delete endpoints."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..config import get_settings
from ..db import get_db
from ..logging_setup import get_logger
from ..models import Document, User
from ..rate_limit import check_document_limit, increment_document_count, ip_spike_arrest
from ..schemas import DocumentResponse, IngestRequest, IngestResponse, SaveDocumentRequest
from ..services import qdrant_client as qd
from ..services.ingestion import run_ingestion
from ..services.llm import haiku_generate_title
from ..services.storage import delete_document_key, put_document_bytes

router = APIRouter(prefix="/v1/documents", tags=["documents"])
log = get_logger(__name__)


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "0.0.0.0"


@router.post("/ingest", response_model=IngestResponse)
async def ingest(
    request: Request,
    body: IngestRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> IngestResponse:
    await ip_spike_arrest(_client_ip(request))
    await check_document_limit(user.id, user.plan)

    settings = get_settings()
    save = body.save_to_library and user.plan in ("pro", "teams")
    purge_after = None
    if not save:
        purge_after = datetime.now(UTC) + timedelta(seconds=settings.ephemeral_retention_seconds)

    doc = Document(
        id=uuid4(),
        user_id=user.id,
        title=body.title,
        source_url=body.source_url,
        source_type=body.source_type,
        source_language=body.detected_language,
        is_saved=save,
        status="processing",
        purge_after=purge_after,
    )
    db.add(doc)
    await db.flush()

    await increment_document_count(db, user.id)

    if not body.client_text_pages:
        # Without client text we'd need to fetch bytes server-side + OCR.
        # The extension is expected to POST client-extracted text for the fast path.
        # Mark as failed if the caller provided neither client text nor a source we can fetch.
        await db.execute(
            update(Document).where(Document.id == doc.id).values(status="failed")
        )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "missing_content",
                "message": (
                    "No client_text_pages provided. Scanned PDFs must be uploaded via "
                    "/v1/documents/ingest-file."
                ),
            },
        )

    pages = [(p.page, p.text) for p in body.client_text_pages]
    await run_ingestion(
        db,
        document_id=doc.id,
        user_id=user.id,
        pages=pages,
        force_language=body.detected_language,
    )

    # Refresh title if none provided.
    if not body.title:
        try:
            title = await haiku_generate_title(
                "\n\n".join(p[1] for p in pages[:3]),
                user.preferred_response_language or "en",
            )
            await db.execute(update(Document).where(Document.id == doc.id).values(title=title))
        except Exception as exc:  # pragma: no cover
            log.warning("title_generation_failed", error=str(exc))

    return IngestResponse(document_id=doc.id, status="ready")


@router.post("/ingest-file", response_model=IngestResponse)
async def ingest_file(
    request: Request,
    file: UploadFile = File(...),
    source_type: str = Form("pdf"),
    detected_language: str | None = Form(None),
    save_to_library: bool = Form(False),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> IngestResponse:
    """Upload path for scanned PDFs or .docx files. Runs OCR via the worker for PDFs."""
    await ip_spike_arrest(_client_ip(request))
    await check_document_limit(user.id, user.plan)

    if source_type not in ("pdf", "docx"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unsupported source_type")

    data = await file.read()
    if not data or len(data) > 50 * 1024 * 1024:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File is empty or larger than 50MB")

    settings = get_settings()
    save = save_to_library and user.plan in ("pro", "teams")
    purge_after = (
        None
        if save
        else datetime.now(UTC) + timedelta(seconds=settings.ephemeral_retention_seconds)
    )

    doc = Document(
        id=uuid4(),
        user_id=user.id,
        title=file.filename,
        source_type=source_type,
        source_language=detected_language,
        is_saved=save,
        status="processing",
        is_scanned=source_type == "pdf",
        purge_after=purge_after,
    )
    db.add(doc)
    await db.flush()

    s3_key: str | None = None
    if save:
        s3_key = put_document_bytes(user.id, doc.id, data, source_type)
        await db.execute(update(Document).where(Document.id == doc.id).values(file_s3_key=s3_key))

    await increment_document_count(db, user.id)

    # Dispatch async work to Celery by task name (keeps API and worker decoupled).
    from celery import Celery  # local import so celery is only required when used

    celery = Celery(broker=get_settings().celery_broker_url)
    celery.send_task(
        "linguadoc.process_uploaded_file",
        kwargs={
            "document_id": str(doc.id),
            "user_id": str(user.id),
            "source_type": source_type,
            "raw_bytes_b64": None if save else _b64(data),
            "s3_key": s3_key,
            "detected_language": detected_language,
        },
    )

    return IngestResponse(document_id=doc.id, status="processing")


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    stmt = select(Document).where(Document.id == document_id, Document.user_id == user.id)
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    await db.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(last_accessed_at=datetime.now(UTC))
    )
    return DocumentResponse.model_validate(doc)


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    saved_only: bool = True,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    stmt = select(Document).where(Document.user_id == user.id)
    if saved_only:
        stmt = stmt.where(Document.is_saved == True)  # noqa: E712
    stmt = stmt.order_by(Document.created_at.desc()).limit(100)
    rows = (await db.execute(stmt)).scalars().all()
    return [DocumentResponse.model_validate(d) for d in rows]


@router.post("/{document_id}/save", response_model=DocumentResponse)
async def save_document(
    document_id: UUID,
    body: SaveDocumentRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    if body.save and user.plan not in ("pro", "teams"):
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            detail={"code": "plan_required", "message": "Save-to-library requires Pro."},
        )
    stmt = select(Document).where(Document.id == document_id, Document.user_id == user.id)
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    await db.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(is_saved=body.save, purge_after=None if body.save else doc.purge_after)
    )
    await db.refresh(doc)
    return DocumentResponse.model_validate(doc)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    stmt = select(Document).where(Document.id == document_id, Document.user_id == user.id)
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    try:
        await qd.delete_document(user_id=user.id, document_id=document_id)
    except Exception as exc:  # pragma: no cover
        log.warning("qdrant_delete_failed", error=str(exc))
    if doc.file_s3_key:
        delete_document_key(doc.file_s3_key)
    await db.delete(doc)
