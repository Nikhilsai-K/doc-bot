from __future__ import annotations

from app.config import get_settings


def test_settings_load_defaults():
    s = get_settings()
    assert s.environment in ("development", "staging", "production")
    assert s.chunk_target_tokens > 0
    assert s.free_daily_document_limit >= 1


def test_cors_origins_includes_web_and_extension():
    s = get_settings()
    origins = s.cors_origins
    assert any("linguadoc" in o or "localhost" in o for o in origins)
    assert any(o.startswith("chrome-extension") for o in origins)
