"""Language detection using lingua-py with a Haiku fallback for low-confidence cases."""

from __future__ import annotations

from functools import lru_cache

from lingua import IsoCode639_1, Language, LanguageDetectorBuilder

from ..config import get_settings

_ISO_TO_APP = {
    IsoCode639_1.EN: "en",
    IsoCode639_1.JA: "ja",
    IsoCode639_1.KO: "ko",
    IsoCode639_1.ZH: "zh",
    IsoCode639_1.ES: "es",
    IsoCode639_1.FR: "fr",
    IsoCode639_1.DE: "de",
    IsoCode639_1.HI: "hi",
    IsoCode639_1.AR: "ar",
    IsoCode639_1.PT: "pt",
    IsoCode639_1.IT: "it",
    IsoCode639_1.RU: "ru",
    IsoCode639_1.VI: "vi",
    IsoCode639_1.TH: "th",
    IsoCode639_1.ID: "id",
}


@lru_cache(maxsize=1)
def _detector() -> "LanguageDetectorBuilder":
    langs = [
        Language.ENGLISH,
        Language.JAPANESE,
        Language.KOREAN,
        Language.CHINESE,
        Language.SPANISH,
        Language.FRENCH,
        Language.GERMAN,
        Language.HINDI,
        Language.ARABIC,
        Language.PORTUGUESE,
        Language.ITALIAN,
        Language.RUSSIAN,
        Language.VIETNAMESE,
        Language.THAI,
        Language.INDONESIAN,
    ]
    return LanguageDetectorBuilder.from_languages(*langs).with_preloaded_language_models().build()


def detect_language_fast(text: str) -> tuple[str | None, float]:
    """Return (iso code, confidence). Returns (None, 0) for empty/indeterminate."""
    sample = text[:8000].strip()
    if not sample:
        return None, 0.0
    det = _detector()
    results = det.compute_language_confidence_values(sample)
    if not results:
        return None, 0.0
    top = results[0]
    code = _ISO_TO_APP.get(top.language.iso_code_639_1, None)
    return code, float(top.value)


async def detect_language_with_fallback(text: str) -> str | None:
    """Use lingua first; if confidence < 0.8, verify via Haiku (fast model)."""
    code, confidence = detect_language_fast(text)
    if confidence >= 0.8 and code is not None:
        return code

    # Low confidence — ask the fast model.
    from .llm import haiku_classify_language  # local import to avoid cycles

    settings = get_settings()
    # If we don't have API access configured, honor the lingua guess.
    if not settings.anthropic_api_key or settings.anthropic_api_key.endswith("changeme"):
        return code
    verified = await haiku_classify_language(text[:2000])
    return verified or code
