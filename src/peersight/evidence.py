"""Evidence links: numbered paragraph markers that let a review cite the paper (v0.4).

Each paragraph of the paper is prefixed with a marker such as "[¶12]". The
review prompt asks the reviewer to cite these markers, and the output is
checked so that a marker pointing outside the paper is reported.
"""

import logging
import re
from typing import List, Set

logger = logging.getLogger(__name__)

_MARKER_RE = re.compile(r"\[¶(\d+)\]")
_PARAGRAPH_SPLIT_RE = re.compile(r"\n\s*\n")


def split_paragraphs(text: str) -> List[str]:
    """Splits text into non-empty paragraphs separated by blank lines."""
    return [p.strip() for p in _PARAGRAPH_SPLIT_RE.split(text) if p.strip()]


def number_paragraphs(text: str) -> str:
    """Prefixes each paragraph with its marker, e.g. '[¶1] First paragraph.'"""
    paragraphs = split_paragraphs(text)
    return "\n\n".join(f"[¶{i}] {p}" for i, p in enumerate(paragraphs, start=1))


def count_paragraphs(text: str) -> int:
    return len(split_paragraphs(text))


def find_cited_markers(review_text: str) -> Set[int]:
    """Returns the paragraph numbers cited anywhere in the review text."""
    return {int(m) for m in _MARKER_RE.findall(review_text or "")}


def find_invalid_markers(review_text: str, paragraph_count: int) -> List[int]:
    """Returns cited markers that do not exist in the paper, sorted."""
    return sorted(
        n for n in find_cited_markers(review_text) if not 1 <= n <= paragraph_count
    )
