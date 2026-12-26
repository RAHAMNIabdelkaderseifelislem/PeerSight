"""Venue fit and format checks (v0.6).

Checks a paper against a venue profile (see venues.py). Each check is one of:
  pass    - the paper meets the requirement
  fail    - the paper does not meet it
  unknown - it cannot be decided from the extracted text (reported, not guessed)

Citation style is not checked here: it needs a reference parser that this
version does not have. It is always reported as unknown.
"""

import re
from dataclasses import dataclass
from typing import List, Optional

from .venues import VenueProfile

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_AUTHOR_LINE_RE = re.compile(
    r"^\s*(?:#+\s*)?(?:\*\*)?(?:corresponding author|authors?)\s*(?:\*\*)?\s*:",
    re.IGNORECASE | re.MULTILINE,
)
_WORDS_PER_PAGE = 500  # rough estimate for plain text, used only in the detail message


@dataclass(frozen=True)
class Check:
    name: str
    status: str  # "pass" | "fail" | "unknown"
    detail: str


def _normalise_heading(line: str) -> str:
    text = line.strip().strip("*").strip()
    text = re.sub(r"^#+\s*", "", text)
    text = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", text)  # "1. Introduction", "2.1 Methods"
    return text.strip().rstrip(":").strip().lower()


def _has_section(paper_text: str, section: str) -> bool:
    wanted = section.strip().lower()
    return any(_normalise_heading(line) == wanted for line in paper_text.splitlines())


def check_format(
    paper_text: str, profile: VenueProfile, page_count: Optional[int] = None
) -> List[Check]:
    checks: List[Check] = []

    # Page limit
    if profile.page_limit is None:
        pass
    elif page_count is not None:
        if page_count <= profile.page_limit:
            checks.append(
                Check(
                    "page limit",
                    "pass",
                    f"{page_count} pages, limit {profile.page_limit}",
                )
            )
        else:
            checks.append(
                Check(
                    "page limit",
                    "fail",
                    f"{page_count} pages, limit {profile.page_limit} (all pages counted)",
                )
            )
    else:
        words = len(paper_text.split())
        checks.append(
            Check(
                "page limit",
                "unknown",
                f"page count not available for this input (about {words // _WORDS_PER_PAGE} pages by word count); limit {profile.page_limit}",
            )
        )

    # Required sections
    for section in profile.required_sections:
        if _has_section(paper_text, section):
            checks.append(Check(f"section: {section}", "pass", "heading found"))
        else:
            checks.append(
                Check(f"section: {section}", "fail", "no heading with this name")
            )

    # Anonymity (only when the venue asks for double-blind review)
    if profile.anonymous is True:
        emails = _EMAIL_RE.findall(paper_text)
        author_lines = _AUTHOR_LINE_RE.findall(paper_text)
        if emails or author_lines:
            found = len(emails) + len(author_lines)
            checks.append(
                Check(
                    "anonymity",
                    "fail",
                    f"{found} possible author-identifying item(s) (emails or author lines)",
                )
            )
        else:
            checks.append(Check("anonymity", "pass", "no emails or author lines found"))

    checks.append(Check("citation style", "unknown", "not checked in this version"))
    return checks


def fit_score(checks: List[Check]) -> Optional[float]:
    """Share of decided checks that pass, from 0.0 to 1.0. None if nothing was decided."""
    decided = [c for c in checks if c.status in ("pass", "fail")]
    if not decided:
        return None
    return sum(1 for c in decided if c.status == "pass") / len(decided)


def report_to_dict(checks: List[Check]) -> dict:
    score = fit_score(checks)
    return {
        "score": None if score is None else round(score, 2),
        "checks": [
            {"name": c.name, "status": c.status, "detail": c.detail} for c in checks
        ],
    }
