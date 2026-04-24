FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install worker deps
COPY apps/worker/pyproject.toml /tmp/worker/
RUN pip install --upgrade pip && pip install /tmp/worker

# Copy api package so worker tasks can import app.services.*
COPY apps/api /app/api
COPY apps/worker /app/worker

ENV PYTHONPATH=/app/api:/app/worker

RUN addgroup --system app && adduser --system --ingroup app app
USER app

WORKDIR /app/worker

CMD ["celery", "-A", "app.celery_app.celery_app", "worker", "--loglevel=info", "--concurrency=4", "-B"]
