# Privacy policy (developer reference)

This is the engineering-side statement. The customer-facing policy lives at `https://linguadoc.app/privacy` (see `apps/web/app/privacy/page.tsx`).

## Data we process

| Data                  | Where stored                | Retention (default)       | Retention (saved) |
| --------------------- | --------------------------- | ------------------------- | ----------------- |
| Document bytes        | S3 (only if OCR path)       | ≤ 1 hour                  | Until user deletes |
| Extracted text        | Postgres (`documents.parsed_text`) | ≤ 1 hour           | Until user deletes |
| Chunk embeddings      | Qdrant Cloud                | ≤ 1 hour                  | Until user deletes |
| Chat messages         | Postgres (`chat_messages`)  | Deleted with the document | Until user deletes |
| User email, plan      | Postgres (`users`) + Clerk  | Until account deletion     | Until account deletion |
| Usage metadata        | Postgres (`usage_ledger`)   | Rolling 13 months          | Rolling 13 months |
| Audit log             | Postgres (`audit_log`)      | Rolling 13 months          | Rolling 13 months |

## What is **never** logged

- Document content (any field `content`, `text`, `parsed_text`, `message`, or `quoted_text` is scrubbed by `app/logging_setup.py` before structlog serializes).
- Chat message bodies. Langfuse traces receive metadata only (language, token counts, latency, chunk count).
- Sentry breadcrumbs are filtered via `send_default_pii=False` + a `before_send` hook that drops request bodies.

## Right to delete / export

- The `DELETE /v1/documents/:id` endpoint cascades to Qdrant, S3, Postgres.
- A future dashboard export endpoint will ship a ZIP of the user's saved documents and chat history.
- Account deletion cascades everywhere via `users.id` FK with `ON DELETE CASCADE`.

## Subprocessors

Maintained in `apps/web/app/privacy/page.tsx`. When adding a new subprocessor, update that page in the same PR.
