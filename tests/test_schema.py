"""Tests for structured review output (schema.py)."""

import json

from peersight import schema

GOOD = {
    "summary": "A method for X.",
    "strengths": "Clear writing.",
    "weaknesses": "1. No ablation.",
    "recommendation": "Major Revision",
}


def test_valid_object_is_accepted():
    assert schema.validate_review(dict(GOOD)) == GOOD


def test_parse_accepts_code_fenced_json():
    raw = "```json\n" + json.dumps(GOOD) + "\n```"
    assert schema.parse_structured(raw) == GOOD


def test_bad_recommendation_is_rejected():
    bad = dict(GOOD, recommendation="Maybe")
    assert schema.validate_review(bad) is None
    assert schema.parse_structured(json.dumps(bad)) is None


def test_extra_key_is_rejected():
    assert schema.validate_review(dict(GOOD, extra="x")) is None


def test_missing_or_empty_fields_are_rejected():
    no_summary = {k: v for k, v in GOOD.items() if k != "summary"}
    assert schema.validate_review(no_summary) is None
    assert schema.validate_review(dict(GOOD, weaknesses="   ")) is None


def test_non_string_field_is_rejected():
    assert schema.validate_review(dict(GOOD, strengths=["a"])) is None


def test_parse_returns_none_for_text_and_empty_input():
    assert schema.parse_structured(None) is None
    assert schema.parse_structured("") is None
    assert schema.parse_structured("Summary: plain text reply") is None
