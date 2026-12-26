"""Citation string checks (v0.7).

Matches in-text citations such as "Smith et al., 2019" or "(Jones, 2020)" against
the reference list by surname and year. This is string matching only. It does
not check any database, DOI, or whether the cited work says what the paper
claims.
"""

import re
from typing import Dict, List, Tuple

from . import parser

_CITE_RE = re.compile(
    r"\b([A-Z][A-Za-z'’\-]+)"
    r"(?:\s+et\s+al\.?|\s+and\s+[A-Z][A-Za-z'’\-]+|\s+&\s+[A-Z][A-Za-z'’\-]+)?"
    r",?\s+\(?((?:19|20)\d{2})[a-z]?\)?"
)
# Capitalised words that are followed by a year but are not authors.
_NOT_AUTHORS = {
    "In",
    "As",
    "By",
    "Since",
    "From",
    "Until",
    "Between",
    "Published",
    "Copyright",
    "Accessed",
    "Retrieved",
    "Received",
    "Accepted",
    "Revised",
    "Figure",
    "Table",
    "Section",
    "Version",
    "Released",
    "Updated",
    "Last",
    "Early",
    "Late",
    "During",
    "Around",
    "About",
    "Before",
    "After",
    "Through",
    "Under",
    "Over",
}


def body_without_references(paper_content: str) -> Tuple[str, List[str]]:
    """Returns (paper body without the reference section, reference entries)."""
    section = parser.find_reference_section(paper_content)
    if not section:
        return paper_content, []
    body = paper_content.replace(section, "")
    return body, parser.extract_references_from_text(section)


def extract_citations(body_text: str) -> List[Tuple[str, str]]:
    """Returns (surname, year) pairs for in-text citations, in order, without duplicates."""
    seen = []
    for match in _CITE_RE.finditer(body_text):
        surname, year = match.group(1), match.group(2)
        if surname in _NOT_AUTHORS:
            continue
        pair = (surname, year)
        if pair not in seen:
            seen.append(pair)
    return seen


def _matches(surname: str, year: str, reference: str) -> bool:
    return (
        re.search(rf"\b{re.escape(surname)}\b", reference, re.IGNORECASE) is not None
        and re.search(rf"\b{re.escape(year)}[a-z]?\b", reference) is not None
    )


def check_citations(paper_content: str) -> Dict:
    """Compares in-text citations with the reference list. Returns a report dict."""
    body, references = body_without_references(paper_content)
    citations = extract_citations(body)
    unmatched = []
    used_refs = set()
    for surname, year in citations:
        hits = [i for i, ref in enumerate(references) if _matches(surname, year, ref)]
        if hits:
            used_refs.update(hits)
        else:
            unmatched.append(f"{surname}, {year}")
    uncited = [ref[:120] for i, ref in enumerate(references) if i not in used_refs]
    return {
        "method": "string match on surname and year; not checked against any database",
        "in_text_citations": len(citations),
        "references": len(references),
        "unmatched_citations": unmatched,
        "uncited_references": uncited,
        "reference_section_found": bool(references),
    }
