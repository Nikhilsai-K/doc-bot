"""Shared fixtures."""

from __future__ import annotations

import os

# Force safe defaults so tests never touch real services.
os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("CLERK_SECRET_KEY", "sk_test_testing")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-changeme")
os.environ.setdefault("VOYAGE_API_KEY", "pa-changeme")
os.environ.setdefault("COHERE_API_KEY", "changeme")
os.environ.setdefault("MISTRAL_API_KEY", "changeme")
os.environ.setdefault("STRIPE_SECRET_KEY", "sk_test_testing")
os.environ.setdefault("STRIPE_WEBHOOK_SECRET", "whsec_testing")

import pytest


@pytest.fixture
def sample_pages() -> list[tuple[int, str]]:
    return [
        (1, "This is page one. It has two sentences.\n\nA second paragraph here."),
        (2, "Page two only has a single short paragraph."),
    ]
