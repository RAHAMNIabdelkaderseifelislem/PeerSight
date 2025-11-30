"""Structural checks on extracted references (v0.4).

These checks run offline. They look for problems that are visible in the text of
each reference: a missing year, no recognisable author name, or a malformed DOI.
They do NOT confirm that a work exists. Existence checks need a bibliographic
lookup, which this version does not perform.
"""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List

_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}[a-z]?\b")
_AUTHOR_RE = re.compile(
    r"(?:[A-Z][A-Za-z'\-]+,\s*(?:[A-Z]\.|[A-Z][a-z]+))"  # Smith, J. / Smith, John
    r"|(?:\b[A-Z]\.\s*[A-Z][A-Za-z'\-]+)"  # J. Smith
)
_DOI_RE = re.compile(r"\b(?:doi:|https?://(?:dx\.)?doi\.org/)\s*(\S+)", re.IGNORECASE)
_DOI_SYNTAX_RE = re.compile(r"^10\.\d{4,9}/\S+$")


@dataclass
class ReferenceCheck:
    reference: str
    issues: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues

    def to_dict(self) -> Dict[str, Any]:
        return {"reference": self.reference, "ok": self.ok, "issues": list(self.issues)}


def check_reference(reference: str) -> ReferenceCheck:
    issues: List[str] = []
    if not _YEAR_RE.search(reference):
        issues.append("no publication year found")
    if not _AUTHOR_RE.search(reference):
        issues.append("no author name in a recognised form")
    doi_match = _DOI_RE.search(reference)
    if doi_match:
        doi = doi_match.group(1).rstrip(".,;)")
        if not _DOI_SYNTAX_RE.match(doi):
            issues.append(f"DOI looks malformed: '{doi}'")
    return ReferenceCheck(reference=reference, issues=issues)


def check_references(references: List[str]) -> List[ReferenceCheck]:
    return [check_reference(ref) for ref in references]


def summarize(checks: List[ReferenceCheck]) -> Dict[str, int]:
    flagged = sum(1 for c in checks if not c.ok)
    return {"total": len(checks), "flagged": flagged, "passed": len(checks) - flagged}


def format_checks_text(checks: List[ReferenceCheck]) -> str:
    """Plain-text lines for the review output. One line per flagged reference."""
    if not checks:
        return "No references were extracted, so none were checked."
    summary = summarize(checks)
    lines = [
        f"{summary['total']} references checked (structure only): "
        f"{summary['passed']} with no issues, {summary['flagged']} flagged."
    ]
    for index, check in enumerate(checks, start=1):
        if not check.ok:
            snippet = check.reference[:120]
            lines.append(f"- [{index}] {snippet} -- {'; '.join(check.issues)}")
    return "\n".join(lines)
