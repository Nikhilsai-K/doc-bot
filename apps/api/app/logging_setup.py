"""Structured logging via structlog. Scrubs document content fields."""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog

_SENSITIVE_KEYS = {"content", "text", "parsed_text", "message", "quoted_text"}


def _scrub_content(_, __, event_dict: dict[str, Any]) -> dict[str, Any]:
    """Replace any known document-content fields with a length marker."""
    for key in list(event_dict.keys()):
        if key in _SENSITIVE_KEYS and isinstance(event_dict[key], str):
            event_dict[key] = f"<redacted:{len(event_dict[key])}chars>"
    return event_dict


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            _scrub_content,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = __name__) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
