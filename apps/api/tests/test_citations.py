from __future__ import annotations

from uuid import uuid4

import pytest

from app.services.citations import validate_citations


class _FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class _FakeDB:
    def __init__(self, valid_ids):
        self.valid_ids = valid_ids

    async def execute(self, _stmt):
        return _FakeResult([(i, 0, 0) for i in self.valid_ids])


@pytest.mark.asyncio
async def test_drops_invalid_chunk_ids():
    real_id = uuid4()
    db = _FakeDB([real_id])
    citations = [
        {"chunk_id": str(real_id), "page": 1, "paragraph": 0, "quoted_text": "hello"},
        {"chunk_id": str(uuid4()), "page": 1, "paragraph": 1, "quoted_text": "nope"},
        {"chunk_id": "not-a-uuid", "page": 1, "paragraph": 2, "quoted_text": "nope"},
    ]
    out = await validate_citations(db, uuid4(), citations)
    assert len(out) == 1
    assert out[0]["chunk_id"] == str(real_id)


@pytest.mark.asyncio
async def test_quoted_text_truncated():
    real_id = uuid4()
    db = _FakeDB([real_id])
    citations = [{"chunk_id": str(real_id), "page": 1, "paragraph": 0, "quoted_text": "x" * 1000}]
    out = await validate_citations(db, uuid4(), citations)
    assert len(out[0]["quoted_text"]) <= 400
