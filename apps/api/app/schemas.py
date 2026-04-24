"""Pydantic request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


SupportedLanguage = Literal[
    "en", "ja", "ko", "zh", "es", "fr", "de", "hi", "ar", "pt", "it", "ru", "vi", "th", "id"
]
DocumentSourceType = Literal["pdf", "docx", "google_doc", "gmail_attachment", "webpage"]
DocumentStatus = Literal["pending", "processing", "ready", "failed"]
Plan = Literal["free", "pro", "teams"]


class ClientTextPage(BaseModel):
    page: int = Field(ge=1)
    text: str


class IngestRequest(BaseModel):
    source_type: DocumentSourceType
    source_url: str | None = None
    title: str | None = None
    client_text_pages: list[ClientTextPage] | None = None
    detected_language: SupportedLanguage | None = None
    save_to_library: bool = False


class IngestResponse(BaseModel):
    document_id: UUID
    status: DocumentStatus


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str | None
    source_type: DocumentSourceType
    source_url: str | None
    source_language: SupportedLanguage | None
    page_count: int | None
    char_count: int | None
    is_scanned: bool
    is_saved: bool
    status: DocumentStatus
    purge_after: datetime | None
    created_at: datetime
    last_accessed_at: datetime | None


class Citation(BaseModel):
    chunk_id: UUID
    page: int
    paragraph: int
    quoted_text: str


class ChatStreamRequest(BaseModel):
    document_id: UUID
    session_id: UUID | None = None
    message: str = Field(min_length=1, max_length=4000)
    user_language: SupportedLanguage


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: Literal["user", "assistant"]
    content: str
    response_language: SupportedLanguage | None
    citations: list[Citation]
    created_at: datetime


class SessionCreateRequest(BaseModel):
    document_id: UUID


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    created_at: datetime


class UsageSnapshot(BaseModel):
    date: str
    plan: Plan
    documents_processed: int
    documents_limit: int
    ocr_pages: int
    ocr_pages_limit: int
    llm_tokens_in: int
    llm_tokens_out: int


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded", "down"]
    version: str
    checks: dict[str, str]


class ErrorResponse(BaseModel):
    code: str
    message: str


class SaveDocumentRequest(BaseModel):
    save: bool = True
