"""Novelty claim listing and related-work overlap (v0.7).

This module lists sentences where the paper claims novelty ("to the best of our
knowledge", "first", "unlike prior work"). It can also compare the paper title
with a list of related titles that the user supplies. It does not search the
literature. Every claim stays "not verified" unless a human checks it.
"""

import re
from typing import Dict, List, Optional

from . import evidence

NOVELTY_PATTERNS = [
    r"to the best of our knowledge",
    r"\bfirst\b",
    r"\bnovel\b",
    r"\bnovelty\b",
    r"for the first time",
    r"unlike (?:prior|previous|existing|earlier) (?:work|methods|approaches|studies)",
    r"\bwe propose\b",
    r"\bnew approach\b",
    r"state[- ]of[- ]the[- ]art",
]
_NOVELTY_RE = re.compile("|".join(NOVELTY_PATTERNS), re.IGNORECASE)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_WORD_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "using",
    "based",
    "of",
    "a",
    "an",
    "in",
    "on",
    "to",
}


def paper_title(paper_content: str) -> str:
    """Returns the first non-empty line, the same rule core uses for web search."""
    for line in paper_content.splitlines():
        if line.strip():
            return line.strip()[:200]
    return ""


def novelty_claims(paper_content: str) -> List[Dict]:
    """Returns sentences with a novelty phrase, each with its paragraph marker."""
    claims = []
    for index, paragraph in enumerate(
        evidence.split_paragraphs(paper_content), start=1
    ):
        for sentence in _SENTENCE_SPLIT_RE.split(paragraph):
            if _NOVELTY_RE.search(sentence):
                claims.append({"marker": index, "sentence": sentence.strip()[:300]})
    return claims


def _tokens(text: str) -> set:
    return {w for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS}


def title_overlap(
    title: str, related_titles: List[str], threshold: float = 0.6
) -> List[Dict]:
    """Returns related titles whose word overlap with `title` is at least `threshold`."""
    own = _tokens(title)
    if not own:
        return []
    hits = []
    for related in related_titles:
        other = _tokens(related)
        if not other:
            continue
        similarity = len(own & other) / len(own | other)
        if similarity >= threshold:
            hits.append({"related": related[:200], "similarity": round(similarity, 2)})
    return hits


def build_report(
    paper_content: str, related_titles: Optional[List[str]] = None
) -> Dict:
    """Builds the novelty report. All claims are marked not verified."""
    report: Dict = {
        "claims": novelty_claims(paper_content),
        "claim_status": "not verified: no literature search was run",
    }
    if related_titles is not None:
        report["overlaps"] = title_overlap(paper_title(paper_content), related_titles)
        report["related_titles_checked"] = len(related_titles)
    return report
