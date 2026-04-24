"""Celery application.

Tasks are named explicitly (``linguadoc.<name>``) so the API can dispatch by
name without importing the worker package.
"""

from __future__ import annotations

import os

from celery import Celery
from celery.schedules import crontab

BROKER = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")

celery_app = Celery(
    "linguadoc",
    broker=BROKER,
    backend=BACKEND,
    include=["app.tasks"],
)
celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_time_limit=300,
    task_soft_time_limit=240,
    task_reject_on_worker_lost=True,
    task_default_retry_delay=10,
    task_annotations={"*": {"rate_limit": "60/m"}},
    result_expires=3600,
    timezone="UTC",
)

celery_app.conf.beat_schedule = {
    "purge-ephemeral-docs": {
        "task": "linguadoc.purge_ephemeral_documents",
        "schedule": 600.0,  # every 10 minutes
    },
    "nightly-eval": {
        "task": "linguadoc.run_nightly_eval",
        "schedule": crontab(hour=3, minute=0),
    },
}
