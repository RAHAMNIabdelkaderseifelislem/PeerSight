import pytest

import peersight
from peersight import api, core


def test_package_exports_review_and_error():
    assert callable(peersight.review)
    assert issubclass(peersight.ReviewError, RuntimeError)


def test_parsed_review_is_returned_as_dict(monkeypatch):
    parsed = {
        "summary": "S",
        "strengths": "A",
        "weaknesses": "B",
        "recommendation": "Accept",
    }
    monkeypatch.setattr(core, "generate_review", lambda **kwargs: (True, parsed))
    result = api.review("paper.txt")
    assert result["parsed"] is True
    assert result["recommendation"] == "Accept"


def test_unparsed_text_is_returned_under_text(monkeypatch):
    monkeypatch.setattr(core, "generate_review", lambda **kwargs: (True, "raw words"))
    result = api.review("paper.txt")
    assert result == {"parsed": False, "text": "raw words"}


def test_failure_raises_review_error(monkeypatch):
    monkeypatch.setattr(core, "generate_review", lambda **kwargs: (False, None))
    with pytest.raises(peersight.ReviewError):
        api.review("missing.txt")


def test_options_are_passed_through(monkeypatch):
    seen = {}

    def fake(**kwargs):
        seen.update(kwargs)
        return True, "x"

    monkeypatch.setattr(core, "generate_review", fake)
    api.review(
        "p.txt",
        provider="openai",
        model="m",
        temperature=0.2,
        venue_file="v.txt",
        check_references=True,
    )
    assert seen["provider_override"] == "openai"
    assert seen["model_override"] == "m"
    assert seen["temperature_override"] == 0.2
    assert seen["venue_file"] == "v.txt"
    assert seen["check_references"] is True
