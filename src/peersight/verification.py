"""Verification pass for a generated review (v0.7).

This pass is deterministic and makes no LLM call. It checks two things:

- Quoted passages (text in double quotes, at least 12 characters) must appear
  word for word in the paper, after whitespace and case are normalised.
- Paragraph markers such as [¶12] must point to a paragraph that exists.

A quote that is not found is not proof of a wrong claim. The reviewer may have
paraphrased, or the paper text may differ after extraction. The report says so.
"""

import re
from typing import Dict, List

from . import evidence

_QUOTE_RE = re.compile(r"\"([^\"\n]{12,400})\"|“([^”\n]{12,400})”")
_DASHES = str.maketrans({"–": "-", "—": "-", "‐": "-"})
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def normalise(text: str) -> str:
    """Lowercases, unifies quotes and dashes, and collapses whitespace."""
    text = text.translate(_DASHES).translate(_QUOTES).lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text.rstrip(".,;:!? ")


def quoted_spans(review_text: str) -> List[str]:
    """Returns the quoted passages in the review, in order."""
    spans = []
    for match in _QUOTE_RE.finditer(review_text):
        spans.append(match.group(1) or match.group(2))
    return spans


def check_quotes(review_text: str, paper_text: str) -> List[Dict]:
    """Returns one entry per quote: {'quote': str, 'found': bool}."""
    haystack = normalise(paper_text)
    results = []
    for span in quoted_spans(review_text):
        needle = normalise(span)
        results.append({"quote": span, "found": bool(needle) and needle in haystack})
    return results


def build_report(review_text: str, paper_text: str, paragraph_count: int) -> Dict:
    """Builds the verification report that is stored with the review."""
    quotes = check_quotes(review_text, paper_text)
    invalid = evidence.find_invalid_markers(review_text, paragraph_count)
    return {
        "quotes": quotes,
        "quotes_checked": len(quotes),
        "quotes_not_found": sum(1 for q in quotes if not q["found"]),
        "invalid_markers": sorted(invalid),
    }
