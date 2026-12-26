"""Language detection and review-language instructions (v0.6).

Detection is a simple heuristic for English, French, and Arabic. It is not a
full language identifier. Use --review-language to override it.
"""

import re
from typing import Dict

SUPPORTED = ("en", "fr", "ar")

_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")
_LETTER_RE = re.compile(r"[^\W\d_]", re.UNICODE)
_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
_EN_STOP = {"the", "and", "of", "is", "that", "with", "for", "this", "we", "are", "in"}
_FR_STOP = {
    "le",
    "la",
    "les",
    "des",
    "et",
    "est",
    "une",
    "dans",
    "pour",
    "que",
    "qui",
    "nous",
    "sont",
    "du",
}

_INSTRUCTIONS: Dict[str, str] = {
    "fr": (
        "Write the body text of every section in French. Keep the section headers exactly "
        'as written in English (for example "## Summary").'
    ),
    "ar": (
        "Write the body text of every section in Modern Standard Arabic. Keep the section "
        'headers exactly as written in English (for example "## Summary").'
    ),
}


def detect_language(text: str) -> str:
    """Returns 'ar', 'fr', or 'en' for a sample of text."""
    sample = (text or "")[:5000]
    letters = _LETTER_RE.findall(sample)
    if not letters:
        return "en"
    arabic = len(_ARABIC_RE.findall(sample))
    if arabic / len(letters) > 0.3:
        return "ar"
    words = [w.lower() for w in _WORD_RE.findall(sample)]
    if not words:
        return "en"
    fr_hits = sum(1 for w in words if w in _FR_STOP)
    en_hits = sum(1 for w in words if w in _EN_STOP)
    if fr_hits / len(words) > 0.06 and fr_hits > en_hits:
        return "fr"
    return "en"


def resolve_language(requested: str, text: str) -> str:
    """Returns the language to review in. 'auto' uses detection."""
    if requested == "auto":
        return detect_language(text)
    if requested in SUPPORTED:
        return requested
    raise ValueError(
        f"Unsupported review language '{requested}'. Use auto, en, fr, or ar."
    )


def language_instruction(language: str) -> str:
    """Extra prompt rule for a non-English review, or '' for English."""
    return _INSTRUCTIONS.get(language, "")
