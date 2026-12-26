"""
JSON schema for a structured review, and the validator for model output.

Providers that support JSON schema output (Ollama, OpenAI-compatible) are asked
for this shape. Other providers, and models that ignore the schema, return
text. parse_structured() returns None for anything that does not validate, and
the caller then falls back to the text parser. No model output is trusted
without this check.
"""

import json
from typing import Any, Dict, Optional

RECOMMENDATIONS = ("Accept", "Minor Revision", "Major Revision", "Reject")
_FIELDS = ("summary", "strengths", "weaknesses")

REVIEW_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "minLength": 1},
        "strengths": {"type": "string"},
        "weaknesses": {"type": "string", "minLength": 1},
        "recommendation": {"type": "string", "enum": list(RECOMMENDATIONS)},
    },
    "required": ["summary", "strengths", "weaknesses", "recommendation"],
    "additionalProperties": False,
}


def _extract_object(raw: str) -> Optional[Dict[str, Any]]:
    """Returns the JSON object in raw, allowing a surrounding code fence."""
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            return None
        try:
            value = json.loads(text[start : end + 1])
        except (TypeError, ValueError):
            return None
    return value if isinstance(value, dict) else None


def validate_review(value: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """Checks the fields and types. Returns a clean dict, or None if invalid."""
    if set(value) != set(REVIEW_SCHEMA["required"]):
        return None
    clean: Dict[str, str] = {}
    for field in _FIELDS:
        item = value.get(field)
        if not isinstance(item, str):
            return None
        clean[field] = item.strip()
    if not clean["summary"] or not clean["weaknesses"]:
        return None
    recommendation = value.get("recommendation")
    if recommendation not in RECOMMENDATIONS:
        return None
    clean["recommendation"] = str(recommendation)
    return clean


def parse_structured(raw: Optional[str]) -> Optional[Dict[str, str]]:
    """Returns a validated review dict from model output, or None."""
    if not raw:
        return None
    obj = _extract_object(raw)
    if obj is None:
        return None
    return validate_review(obj)
