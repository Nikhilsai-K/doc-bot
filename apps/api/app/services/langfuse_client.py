"""Langfuse tracing context manager.

Never logs document content. Only metadata + token counts + latency.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Any
from uuid import uuid4

try:
    from langfuse import Langfuse
except ImportError:  # pragma: no cover
    Langfuse = None  # type: ignore

from ..config import get_settings
from ..logging_setup import get_logger

log = get_logger(__name__)

_client: Any = None


def _get_client() -> Any:
    global _client
    if _client is not None:
        return _client
    settings = get_settings()
    if Langfuse is None:
        return None
    if not settings.langfuse_public_key or settings.langfuse_public_key.endswith("changeme"):
        return None
    _client = Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        host=settings.langfuse_host,
    )
    return _client


class _Tracer:
    def __init__(self, trace_id: str) -> None:
        self.trace_id = trace_id
        self._start = time.time()
        self._span = None

    def update(self, **kwargs: Any) -> None:
        if self._span is None:
            return
        try:
            self._span.update(**kwargs)
        except Exception as exc:  # pragma: no cover
            log.warning("langfuse.update_failed", error=str(exc))


@contextmanager
def trace_llm_call(*, name: str, user_id: str | None = None, metadata: dict | None = None):
    client = _get_client()
    trace_id = str(uuid4())
    tracer = _Tracer(trace_id)
    if client is None:
        yield tracer
        return
    try:
        trace = client.trace(id=trace_id, name=name, user_id=user_id, metadata=metadata or {})
        span = trace.span(name=name, metadata=metadata or {})
        tracer._span = span
        try:
            yield tracer
        finally:
            latency_ms = int((time.time() - tracer._start) * 1000)
            span.update(metadata={**(metadata or {}), "latency_ms": latency_ms})
            span.end()
            trace.update()
    except Exception as exc:  # pragma: no cover
        log.warning("langfuse.trace_failed", error=str(exc))
        yield tracer
