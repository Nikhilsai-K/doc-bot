from __future__ import annotations

from app.services.language import detect_language_fast


def test_detect_english():
    code, conf = detect_language_fast(
        "This is a long paragraph in English that should be detected with high confidence."
    )
    assert code == "en"
    assert conf > 0.5


def test_detect_japanese():
    code, conf = detect_language_fast(
        "これは日本語のサンプル文書です。確認テストをしています。"
    )
    assert code == "ja"
    assert conf > 0.5


def test_detect_empty():
    code, conf = detect_language_fast("")
    assert code is None
    assert conf == 0.0
