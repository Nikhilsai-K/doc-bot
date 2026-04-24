# LinguaDoc

LinguaDoc is a Chromium browser extension (Chrome / Edge / Brave, Manifest V3) plus backend that lets users chat with any document — PDFs, Word docs, Google Docs, Gmail attachments — in their own language, even when the document is in a different language.

This monorepo contains:

| Path                   | What it is                                                                    |
| ---------------------- | ----------------------------------------------------------------------------- |
| `apps/extension`       | Manifest V3 extension: service worker + content script + React sidebar        |
| `apps/api`             | FastAPI backend (auth, ingest, streaming chat, billing, webhooks)             |
| `apps/worker`          | Celery workers (OCR, embedding, ephemeral-doc purge, nightly eval)            |
| `apps/web`             | Next.js 15 landing + dashboard + legal pages                                  |
| `packages/shared-types`| TypeScript types shared between extension and web                             |
| `infra/terraform`      | AWS + Cloudflare provisioning                                                 |
| `.github/workflows`    | CI (lint / typecheck / test / bundle-size) + deploy (Fly.io + Vercel)         |

## Quickstart (local dev)

Prereqs: Docker, Node ≥20, pnpm 9, Python 3.12.

```bash
# 1. Bring up Postgres / Redis / Qdrant / MinIO / Langfuse and run migrations.
./scripts/dev-up.sh

# 2. Install JS deps and start the web app.
pnpm install
pnpm dev:web             # → http://localhost:3000

# 3. Start the API (in another shell).
cd apps/api
source .venv/bin/activate
cp ../../.env.example .env     # then fill in keys
uvicorn app.main:app --reload  # → http://localhost:8000

# 4. Start a Celery worker (in another shell).
cd apps/worker
pip install -e .
celery -A app.celery_app.celery_app worker --loglevel=info -B

# 5. Build and load the extension.
pnpm --filter @linguadoc/extension dev
#   → chrome://extensions → "Load unpacked" → apps/extension/dist
```

## Environment variables

Every key lives in [`.env.example`](./.env.example). To actually run the full pipeline you will need:

- **Anthropic** API key (Sonnet 4.5 + Haiku 4.5)
- **Voyage AI** API key (embeddings)
- **Cohere** API key (reranker — optional; pipeline degrades gracefully without it)
- **Mistral** API key (OCR — only needed for scanned PDFs)
- **Clerk** secret + publishable key (auth)
- **Stripe** keys + price IDs (Phase 3 billing)
- **Langfuse** keys (observability — self-hosted by default)

## Architecture

See [`ARCHITECTURE_DECISIONS.md`](./ARCHITECTURE_DECISIONS.md) for the full rationale.

```
┌─────────────────────────────────────────────────────────┐
│  Chromium (Chrome / Edge / Brave)                       │
│  ┌────────────────┐      ┌──────────────────────────┐   │
│  │ Service Worker │◀────▶│ Content Script + Sidebar │   │
│  └───────┬────────┘      └──────────────────────────┘   │
└──────────┼───────────────────────┼──────────────────────┘
           │ HTTPS + Clerk JWT     │ pdf.js in Web Worker
           ▼                       ▼
    Cloudflare WAF            (extracts locally; never uploaded)
           │
           ▼
    FastAPI (Fly.io)
     ├─ Postgres (documents, sessions, usage)
     ├─ Redis (rate limits, cache)
     ├─ Qdrant Cloud (multi-tenant vector search)
     └─ Celery workers
         ├─ Mistral OCR (when PDF is scanned)
         ├─ Voyage embeddings
         └─ Ephemeral-doc purge every 10 min
```

## Security & privacy

- **Default ephemeral**: documents deleted within 1h (S3 + Qdrant + Postgres) via a Celery beat sweep.
- **Row-level security** on `documents` / `chat_sessions` / `chat_messages` / `document_chunks`.
- **No document content logged** in app logs or Langfuse prompts — `logging_setup.py` scrubs `content`/`text`/`message`/`quoted_text` fields.
- **TLS 1.3 in transit, AES-256 at rest.**
- **Rate limits**: per-user/day + per-IP spike arrest.
- **CSP**: strict on dashboard; MV3 extension inherits default strict CSP.

See [`PRIVACY.md`](./PRIVACY.md) and [`PERMISSIONS.md`](./PERMISSIONS.md).

## Chrome Web Store submission

See [`store_listing.md`](./store_listing.md) for the copy, screenshots spec, and permission justifications that go into the Chrome Web Store dashboard.

To produce the upload zip:

```bash
./scripts/package-extension.sh
# → linguadoc-extension.zip at repo root
```

## Licensing

Proprietary, all rights reserved. Contact hello@linguadoc.app for licensing questions.
