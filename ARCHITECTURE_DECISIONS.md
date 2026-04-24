# Architecture Decisions

This document captures every non-obvious decision made while designing LinguaDoc. Updated as architecture changes.

## AD-001 — Direct Anthropic SDK, no LangChain

LangChain adds indirection, brittle abstractions, and version churn. The chat flow is:
`HyDE rewrite → hybrid retrieval → rerank → Sonnet stream with tool-use citations`. Each step is a few dozen lines of Python calling well-documented APIs. We keep LlamaIndex available for indexing primitives we might want later (hierarchical chunking, multi-vector); today we only use a paragraph-aware chunker and Voyage embeddings directly.

## AD-002 — Client-side PDF extraction first

Shipping PDF bytes to the backend would double our bandwidth, increase latency, and force us to handle intranet-PDF auth. `pdf.js` in a Web Worker is 100% reliable for text-based PDFs and returns per-page text + char counts in <1s for typical documents. We fall back to backend OCR only when `pdf.js` yields <100 chars/page across 3 sample pages (strong signal of a scan).

## AD-003 — One Qdrant collection, multi-tenant by payload filter

Separate collections per user would explode the cluster count in Qdrant Cloud (documents delete/create constantly in ephemeral mode). A single `linguadoc_chunks` collection with keyword indexes on `user_id` and `document_id` gives sub-20 ms filtered search. Tenant isolation is enforced in three places:

1. Payload filter at query time (defense at the vector store).
2. Application-level `user_id` on every query in `retrieval.py`.
3. Postgres RLS policies on `documents` / `chat_sessions` / `chat_messages` / `document_chunks`.

## AD-004 — Ephemeral-by-default storage

Document data is the hottest privacy concern. The default policy is:

- Text is written to Postgres only long enough for chunks/embeddings to exist; the raw `documents.parsed_text` column is still purged after 1h.
- Qdrant points and S3 objects are deleted in the same 10-minute sweep (saga pattern — next tick retries on partial failure).
- Only `documents.is_saved = TRUE` documents survive past the TTL.

The TTL sweeper is idempotent: it re-queries purge candidates each run and is safe to lose a sweep.

## AD-005 — SSE over WebSockets

Chat streaming is fire-and-forget server→client. SSE is simpler, survives Cloudflare out of the box, and doesn't require a stateful process. The service worker in the extension proxies the SSE connection so the sidebar iframe can be re-mounted (or briefly closed) without killing the chat.

## AD-006 — HyDE query rewrite in the document's language

Cross-lingual retrieval with Voyage `voyage-3` works, but is dramatically better when the query vector is in the document's language. We use Haiku to write a 1–2 sentence hypothetical answer in the document's language before embedding. Costs a few hundred tokens per request.

## AD-007 — Cohere rerank is a soft dependency

Rerank improves faithfulness noticeably, but a missing/rate-limited Cohere key must not kill chat. `retrieval.py` falls back to the fused-rank order when Cohere is unavailable. Failures are logged; rerank is best-effort.

## AD-008 — Citations are a tool call, validated server-side

We define a `cite` tool and let the model call it every time it makes a factual claim. Citations are streamed as their own SSE events so the UI can render chips incrementally. After streaming, the server re-validates every `chunk_id` against Postgres. Invalid citations are dropped (not regenerated in Phase 1 to keep latency low; we can add a single retry in Phase 2 if faithfulness scores drop).

## AD-009 — Celery + Redis, not Temporal / Inngest

For OCR, embeddings, and nightly evals we need at-most-once-ish task execution, retries with exponential backoff, and a beat scheduler for the 10-minute purge. Celery delivers all of that in 20 lines of config and we already have Redis for rate limits. Revisit if workflow complexity grows (Phase 4+).

## AD-010 — Clerk for auth across three surfaces

The extension, web dashboard, and API all need to agree on "who is this user." Clerk ships SDKs for all three (including an MV3-aware Chrome extension SDK) and issues short-lived JWTs the API verifies against Clerk's JWKS. Row-level security in Postgres uses the Clerk-derived UUID so we never need session cookies on the API side.

## AD-011 — Manifest V3 strict, minimum permissions

Permissions requested: `activeTab`, `storage`, `scripting`, `webRequest`, `<all_urls>`. Justifications are in [`PERMISSIONS.md`](./PERMISSIONS.md). No `tabs`, no `history`, no `downloads`, no remote code execution, no inline scripts. The sidebar is a packaged HTML page loaded via `web_accessible_resources`.

## AD-012 — Structured logging with content scrubbing

structlog + a custom processor that replaces any field named `content` / `text` / `parsed_text` / `message` / `quoted_text` with `<redacted:Nchars>`. Sentry uses the same scrub via `before_send`. Langfuse traces store counts + metadata only — never raw text.

## AD-013 — Chunks do not cross page boundaries

Citations are useless if the chunk spans pages 3 and 4 — the user can't scroll to "page 3.5". Chunking is bounded by page; within a page we merge paragraphs up to ~400 tokens, and hard-split long paragraphs on sentence-ish boundaries. Cost: a few more chunks. Benefit: 100% citation accuracy at the page level.

## AD-014 — Stripe subscriptions per user, not per team

Phase 3 ships Pro ($9/mo) and Teams ($29/mo). Both are modeled as single-customer subscriptions keyed on `users.stripe_customer_id`. Teams features (shared libraries, admin console) land in Phase 4 where we add a `teams` table with membership records. No schema change in Phase 3.

## AD-015 — Eval runs offline in CI, online nightly

The nightly Celery beat job pulls staging. A cut-down version reads `apps/api/evals/goldens/*.json` during CI and does keyword-presence scoring against the bundled reference answers — fast enough for every PR and never touches external APIs. Regression-worthy drops trigger the Slack alert from the nightly run.
