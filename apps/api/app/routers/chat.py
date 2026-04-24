"""Streaming chat endpoint (SSE) + session history endpoints."""

from __future__ import annotations

import json
import time
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from ..auth import get_current_user
from ..db import get_db
from ..logging_setup import get_logger
from ..models import ChatMessage, ChatSession, Document, User
from ..rate_limit import increment_tokens, ip_spike_arrest
from ..schemas import ChatMessageResponse, ChatStreamRequest, SessionCreateRequest, SessionResponse
from ..services.citations import validate_citations
from ..services.llm import haiku_hyde, stream_chat_answer
from ..services.retrieval import retrieve

router = APIRouter(prefix="/v1/chat", tags=["chat"])
log = get_logger(__name__)


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "0.0.0.0"


@router.post("/sessions", response_model=SessionResponse)
async def create_session(
    body: SessionCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionResponse:
    stmt = select(Document).where(Document.id == body.document_id, Document.user_id == user.id)
    doc = (await db.execute(stmt)).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    session = ChatSession(id=uuid4(), user_id=user.id, document_id=body.document_id)
    db.add(session)
    await db.flush()
    return SessionResponse.model_validate(session)


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions(
    document_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SessionResponse]:
    stmt = select(ChatSession).where(ChatSession.user_id == user.id)
    if document_id:
        stmt = stmt.where(ChatSession.document_id == document_id)
    stmt = stmt.order_by(ChatSession.created_at.desc()).limit(50)
    rows = (await db.execute(stmt)).scalars().all()
    return [SessionResponse.model_validate(s) for s in rows]


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageResponse])
async def get_messages(
    session_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChatMessageResponse]:
    # ownership check
    stmt = select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user.id)
    if (await db.execute(stmt)).scalar_one_or_none() is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [
        ChatMessageResponse(
            id=m.id,
            role=m.role,  # type: ignore[arg-type]
            content=m.content,
            response_language=m.response_language,  # type: ignore[arg-type]
            citations=m.citations or [],  # type: ignore[arg-type]
            created_at=m.created_at,
        )
        for m in rows
    ]


async def _load_history(db: AsyncSession, session_id: UUID, limit: int = 10) -> list[dict]:
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
    )
    rows = list(reversed((await db.execute(stmt)).scalars().all()))
    return [{"role": m.role, "content": m.content} for m in rows]


@router.post("/stream")
async def chat_stream(
    request: Request,
    body: ChatStreamRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EventSourceResponse:
    await ip_spike_arrest(_client_ip(request))

    # Ownership check
    doc_stmt = select(Document).where(Document.id == body.document_id, Document.user_id == user.id)
    doc = (await db.execute(doc_stmt)).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    if doc.status != "ready":
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail={"code": "document_not_ready", "message": "Document is still processing."},
        )

    # Session resolution / creation
    session_id = body.session_id
    if session_id is not None:
        stmt = select(ChatSession).where(
            ChatSession.id == session_id, ChatSession.user_id == user.id
        )
        if (await db.execute(stmt)).scalar_one_or_none() is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    else:
        session = ChatSession(id=uuid4(), user_id=user.id, document_id=body.document_id)
        db.add(session)
        await db.flush()
        session_id = session.id

    # Persist user message
    user_msg = ChatMessage(
        session_id=session_id,
        role="user",
        content=body.message,
        response_language=body.user_language,
    )
    db.add(user_msg)
    await db.flush()
    await db.commit()  # commit before streaming so the row is visible

    history = await _load_history(db, session_id, limit=10)

    # HyDE rewrite in document's language for vector recall
    doc_lang = doc.source_language or "en"
    hypothetical = await haiku_hyde(body.message, doc_lang)

    # Retrieve top chunks
    chunks = await retrieve(
        db,
        user_id=user.id,
        document_id=body.document_id,
        query_text=body.message,
        hypothetical_answer=hypothetical,
        top_k=8,
    )

    async def event_stream():
        start = time.time()
        assistant_id = uuid4()
        collected_text: list[str] = []
        collected_citations: list[dict] = []
        tokens_in = 0
        tokens_out = 0
        trace_id = ""

        yield {"event": "session", "data": json.dumps({"session_id": str(session_id)})}

        try:
            async for ev in stream_chat_answer(
                user_id=user.id,
                document_id=body.document_id,
                user_message=body.message,
                user_language=body.user_language,
                document_language=doc_lang,
                history=history[:-1],  # drop the just-added user message (replayed explicitly)
                chunks=chunks,
                trace_metadata={
                    "source_lang": doc_lang,
                    "target_lang": body.user_language,
                    "chunks_retrieved": len(chunks),
                },
            ):
                if ev["type"] == "token":
                    collected_text.append(ev["delta"])
                    yield {"event": "token", "data": json.dumps({"delta": ev["delta"]})}
                elif ev["type"] == "citation":
                    collected_citations.append(ev["data"])
                    yield {"event": "citation", "data": json.dumps({"citation": ev["data"]})}
                elif ev["type"] == "usage":
                    tokens_in = ev["tokens_in"]
                    tokens_out = ev["tokens_out"]
                    trace_id = ev["trace_id"]
        except Exception as exc:
            log.exception("chat.stream_failed", error=str(exc))
            yield {
                "event": "error",
                "data": json.dumps(
                    {"code": "chat_failed", "message": "We had trouble answering. Please try again."}
                ),
            }
            return

        # Post-process: validate citations against real chunks
        valid = await validate_citations(db, body.document_id, collected_citations)

        latency_ms = int((time.time() - start) * 1000)
        assistant_msg = ChatMessage(
            id=assistant_id,
            session_id=session_id,
            role="assistant",
            content="".join(collected_text),
            response_language=body.user_language,
            citations=valid,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            langfuse_trace_id=trace_id or None,
        )
        db.add(assistant_msg)
        await increment_tokens(db, user.id, tokens_in, tokens_out)
        await db.commit()

        yield {
            "event": "done",
            "data": json.dumps(
                {
                    "message_id": str(assistant_id),
                    "tokens_in": tokens_in,
                    "tokens_out": tokens_out,
                    "latency_ms": latency_ms,
                    "citations": valid,
                }
            ),
        }

    return EventSourceResponse(event_stream(), ping=15)
