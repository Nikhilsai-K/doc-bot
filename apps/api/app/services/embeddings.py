"""Voyage AI embedding client with batching + retries."""

from __future__ import annotations

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

from ..config import get_settings

_VOYAGE_URL = "https://api.voyageai.com/v1/embeddings"


class VoyageClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.voyage_api_key
        self.model = settings.voyage_model
        self.batch_size = settings.voyage_batch_size

    @retry(stop=stop_after_attempt(4), wait=wait_exponential_jitter(initial=1, max=16))
    async def _call(self, inputs: list[str], input_type: str) -> list[list[float]]:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                _VOYAGE_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "input": inputs,
                    "model": self.model,
                    "input_type": input_type,
                },
            )
            resp.raise_for_status()
            data = resp.json()
        # Voyage returns data in submission order.
        return [item["embedding"] for item in data["data"]]

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            out.extend(await self._call(batch, "document"))
        return out

    async def embed_query(self, text: str) -> list[float]:
        result = await self._call([text], "query")
        return result[0]


def get_voyage_client() -> VoyageClient:
    return VoyageClient()
