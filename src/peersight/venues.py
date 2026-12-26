"""Venue profiles: the requirements a target venue states for submissions (v0.4).

A profile is written by the user as plain "Key: value" lines, either pasted
into a file or passed as text. No network lookup is done here.
"""

import logging
from dataclasses import dataclass, field
from typing import List, Optional

logger = logging.getLogger(__name__)

_KNOWN_KEYS = {
    "name",
    "page limit",
    "anonymous",
    "citation style",
    "required sections",
    "notes",
}


@dataclass(frozen=True)
class VenueProfile:
    name: str
    page_limit: Optional[int] = None
    anonymous: Optional[bool] = None
    citation_style: Optional[str] = None
    required_sections: List[str] = field(default_factory=list)
    notes: str = ""


def _parse_bool(value: str) -> Optional[bool]:
    lowered = value.strip().lower()
    if lowered in ("yes", "true", "1"):
        return True
    if lowered in ("no", "false", "0"):
        return False
    return None


def parse_venue_text(text: str) -> VenueProfile:
    """Parses "Key: value" lines into a VenueProfile.

    Unknown keys are ignored with a warning. Raises ValueError when the profile
    has no name or a page limit that is not a positive integer.
    """
    fields = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if key not in _KNOWN_KEYS:
            logger.warning(f"Ignoring unknown venue profile key: '{key}'")
            continue
        fields[key] = value

    name = fields.get("name", "")
    if not name:
        raise ValueError("Venue profile needs a 'Name:' line.")

    page_limit: Optional[int] = None
    if "page limit" in fields and fields["page limit"]:
        try:
            page_limit = int(fields["page limit"])
        except ValueError:
            raise ValueError(
                f"Venue 'Page limit' must be a whole number, got '{fields['page limit']}'."
            ) from None
        if page_limit <= 0:
            raise ValueError("Venue 'Page limit' must be positive.")

    sections_raw = fields.get("required sections", "")
    required_sections = [s.strip() for s in sections_raw.split(";") if s.strip()]

    return VenueProfile(
        name=name,
        page_limit=page_limit,
        anonymous=_parse_bool(fields["anonymous"]) if "anonymous" in fields else None,
        citation_style=fields.get("citation style") or None,
        required_sections=required_sections,
        notes=fields.get("notes", ""),
    )


def load_venue_file(path: str) -> VenueProfile:
    with open(path, "r", encoding="utf-8") as handle:
        return parse_venue_text(handle.read())


def venue_prompt_block(profile: Optional[VenueProfile]) -> str:
    """Returns the venue requirements as text for the review prompt, or ''."""
    if profile is None:
        return ""
    lines = [f"Target venue: {profile.name}"]
    if profile.page_limit is not None:
        lines.append(f"Page limit: {profile.page_limit}")
    if profile.anonymous is not None:
        lines.append(
            "Double-blind review: "
            + ("yes (author identity must not appear)" if profile.anonymous else "no")
        )
    if profile.citation_style:
        lines.append(f"Citation style: {profile.citation_style}")
    if profile.required_sections:
        lines.append("Required sections: " + "; ".join(profile.required_sections))
    if profile.notes:
        lines.append(f"Venue notes: {profile.notes}")
    return "\n".join(lines)
