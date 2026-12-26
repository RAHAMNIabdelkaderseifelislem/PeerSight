"""Public Python API (v0.5).

Example:
    import peersight
    result = peersight.review("paper.txt", venue_file="venue.txt")
    print(result["recommendation"])

`review()` returns a dict. When the model output has all required sections,
the dict has `parsed=True` plus `summary`, `strengths`, `weaknesses`, and
`recommendation`. Otherwise it has `parsed=False` and the cleaned text under
`text`. Any failure raises ReviewError.
"""

from typing import Any, Dict, Optional

from . import core


class ReviewError(RuntimeError):
    """Raised when a review could not be generated. See the logs for details."""


def review(
    paper_path: str,
    *,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    venue_file: Optional[str] = None,
    check_references: bool = False,
    reviewers: int = 1,
    check_citations: bool = False,
    check_novelty: bool = False,
) -> Dict[str, Any]:
    ok, data = core.generate_review(
        paper_path=paper_path,
        model_override=model,
        temperature_override=temperature,
        check_references=check_references,
        provider_override=provider,
        venue_file=venue_file,
        reviewers=reviewers,
        check_citations_flag=check_citations,
        check_novelty_flag=check_novelty,
    )
    if not ok or data is None:
        raise ReviewError(f"Review generation failed for '{paper_path}'.")
    if isinstance(data, dict):
        return {"parsed": True, **data}
    return {"parsed": False, "text": data}
