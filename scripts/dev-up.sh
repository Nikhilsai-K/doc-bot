#!/usr/bin/env bash
# Bring up the local dev stack: Postgres, Redis, Qdrant, MinIO, Langfuse.
# Then run Alembic migrations and create the Qdrant collection.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "▶ Starting docker-compose stack..."
docker compose -f docker-compose.dev.yml up -d

echo "▶ Waiting for Postgres..."
until docker compose -f docker-compose.dev.yml exec -T postgres pg_isready -U linguadoc >/dev/null 2>&1; do
  sleep 1
done

echo "▶ Running Alembic migrations..."
(
  cd apps/api
  if [ ! -d .venv ]; then
    python3.12 -m venv .venv
    ./.venv/bin/pip install -e '.[dev]'
  fi
  DATABASE_URL_SYNC=${DATABASE_URL_SYNC:-postgresql://linguadoc:linguadoc@localhost:5432/linguadoc} \
    ./.venv/bin/alembic upgrade head
)

echo "▶ Dev stack is up:"
echo "  Postgres: localhost:5432"
echo "  Redis:    localhost:6379"
echo "  Qdrant:   http://localhost:6333"
echo "  MinIO:    http://localhost:9001 (minioadmin/minioadmin)"
echo "  Langfuse: http://localhost:3100"
