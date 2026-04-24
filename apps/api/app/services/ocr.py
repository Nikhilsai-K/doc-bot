"""Mistral OCR API client.

Called from the worker for scanned / image-based PDFs. Returns per-page text.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

from ..config import get_settings

_MISTRAL_URL = "https://api.mistral.ai/v1/ocr"


@dataclass
class OCRResult:
    pages: list[tuple[int, str]]
    page_count: int
    cost_cents: int


@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=2, max=16))
async def run_ocr_on_pdf_bytes(pdf_bytes: bytes) -> OCRResult:
    """Submit PDF bytes to Mistral OCR and return extracted pages."""
    settings = get_settings()
    if not settings.mistral_api_key or settings.mistral_api_key == "changeme":
        raise RuntimeError("Mistral OCR API key not configured.")

    payload = {
        "model": settings.mistral_ocr_model,
        "document": {
            "type": "document_base64",
            "document_base64": base64.b64encode(pdf_bytes).decode("ascii"),
        },
        "include_image_base64": False,
    }
    headers = {
        "Authorization": f"Bearer {settings.mistral_api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(_MISTRAL_URL, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    pages: list[tuple[int, str]] = []
    for page in data.get("pages", []):
        page_index = int(page.get("index", len(pages)))
        markdown = page.get("markdown") or page.get("text") or ""
        pages.append((page_index + 1, markdown))

    page_count = len(pages)
    # Mistral OCR is ~1 cent/page public pricing; tweak per actual invoice.
    cost_cents = page_count
    return OCRResult(pages=pages, page_count=page_count, cost_cents=cost_cents)
