"""initial schema

Revision ID: 0001
Revises:
Create Date: 2025-01-15
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("clerk_user_id", sa.String(), nullable=False, unique=True),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("preferred_response_language", sa.String(length=8), server_default="en"),
        sa.Column("plan", sa.String(length=16), nullable=False, server_default="free"),
        sa.Column("stripe_customer_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_clerk_user_id", "users", ["clerk_user_id"], unique=True)

    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.Text()),
        sa.Column("source_url", sa.Text()),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_language", sa.String(length=8)),
        sa.Column("page_count", sa.Integer()),
        sa.Column("char_count", sa.Integer()),
        sa.Column("is_scanned", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("is_saved", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("file_s3_key", sa.Text()),
        sa.Column("parsed_text", sa.Text()),
        sa.Column("parsed_text_tsv", postgresql.TSVECTOR()),
        sa.Column("ocr_cost_cents", sa.Integer(), server_default="0"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("last_accessed_at", sa.DateTime(timezone=True)),
        sa.Column("purge_after", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_documents_user_id", "documents", ["user_id"])
    op.execute("CREATE INDEX documents_tsv_idx ON documents USING GIN(parsed_text_tsv)")
    op.execute(
        "CREATE INDEX documents_purge_idx ON documents(purge_after) WHERE is_saved = FALSE"
    )

    op.create_table(
        "document_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("paragraph", sa.Integer(), nullable=False),
        sa.Column("char_start", sa.Integer(), nullable=False),
        sa.Column("char_end", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("text_tsv", postgresql.TSVECTOR()),
        sa.Column("qdrant_point_id", postgresql.UUID(as_uuid=True), nullable=False),
    )
    op.create_index("ix_document_chunks_document_id", "document_chunks", ["document_id"])
    op.execute("CREATE INDEX chunks_tsv_idx ON document_chunks USING GIN(text_tsv)")

    op.create_table(
        "chat_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chat_sessions_user_id", "chat_sessions", ["user_id"])
    op.create_index("ix_chat_sessions_document_id", "chat_sessions", ["document_id"])

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("response_language", sa.String(length=8)),
        sa.Column("citations", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column("tokens_in", sa.Integer(), server_default="0"),
        sa.Column("tokens_out", sa.Integer(), server_default="0"),
        sa.Column("latency_ms", sa.Integer(), server_default="0"),
        sa.Column("langfuse_trace_id", sa.String()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chat_messages_session_id", "chat_messages", ["session_id"])

    op.create_table(
        "usage_ledger",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("documents_processed", sa.Integer(), server_default="0"),
        sa.Column("ocr_pages", sa.Integer(), server_default="0"),
        sa.Column("llm_tokens_in", sa.Integer(), server_default="0"),
        sa.Column("llm_tokens_out", sa.Integer(), server_default="0"),
        sa.UniqueConstraint("user_id", "date", name="uq_usage_user_date"),
    )
    op.create_index("ix_usage_user_id", "usage_ledger", ["user_id"])

    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True)),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=32)),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True)),
        sa.Column("metadata", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("ip", postgresql.INET()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_audit_user_id", "audit_log", ["user_id"])

    # Row-level security. App always sets linguadoc.current_user_id before queries in
    # the production deployment path; direct-DB sessions bypass (role must be superuser
    # or have BYPASSRLS). Defence-in-depth on top of application-level filtering.
    for tbl in ("documents", "document_chunks", "chat_sessions", "chat_messages"):
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY")

    op.execute(
        """
        CREATE POLICY documents_isolation ON documents
        USING (user_id = current_setting('linguadoc.current_user_id', true)::uuid)
        WITH CHECK (user_id = current_setting('linguadoc.current_user_id', true)::uuid)
        """
    )
    op.execute(
        """
        CREATE POLICY chat_sessions_isolation ON chat_sessions
        USING (user_id = current_setting('linguadoc.current_user_id', true)::uuid)
        WITH CHECK (user_id = current_setting('linguadoc.current_user_id', true)::uuid)
        """
    )
    op.execute(
        """
        CREATE POLICY document_chunks_isolation ON document_chunks
        USING (document_id IN (
            SELECT id FROM documents WHERE user_id = current_setting('linguadoc.current_user_id', true)::uuid
        ))
        """
    )
    op.execute(
        """
        CREATE POLICY chat_messages_isolation ON chat_messages
        USING (session_id IN (
            SELECT id FROM chat_sessions WHERE user_id = current_setting('linguadoc.current_user_id', true)::uuid
        ))
        """
    )


def downgrade() -> None:
    for tbl in ("chat_messages", "chat_sessions", "document_chunks", "documents"):
        op.execute(f"DROP POLICY IF EXISTS {tbl}_isolation ON {tbl}")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY")
    op.drop_table("audit_log")
    op.drop_table("usage_ledger")
    op.drop_table("chat_messages")
    op.drop_table("chat_sessions")
    op.drop_table("document_chunks")
    op.drop_table("documents")
    op.drop_table("users")
