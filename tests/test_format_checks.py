from peersight import format_checks as fc
from peersight.venues import VenueProfile

PAPER = """Title

## Abstract
Short abstract.

## 1. Introduction
Text with a contact email person@example.org.

## Related Work
More text.
"""


def test_page_limit_pass_and_fail_with_known_page_count():
    profile = VenueProfile(name="X", page_limit=8)
    assert fc.check_format(PAPER, profile, page_count=6)[0].status == "pass"
    assert fc.check_format(PAPER, profile, page_count=9)[0].status == "fail"


def test_page_limit_is_unknown_for_plain_text():
    profile = VenueProfile(name="X", page_limit=8)
    check = fc.check_format(PAPER, profile)[0]
    assert check.name == "page limit"
    assert check.status == "unknown"


def test_required_sections_match_headings_ignoring_numbers_and_case():
    profile = VenueProfile(
        name="X", required_sections=["Introduction", "related work", "Ethics"]
    )
    results = {c.name: c.status for c in fc.check_format(PAPER, profile)}
    assert results["section: Introduction"] == "pass"
    assert results["section: related work"] == "pass"
    assert results["section: Ethics"] == "fail"


def test_anonymity_fails_when_email_present():
    profile = VenueProfile(name="X", anonymous=True)
    results = {c.name: c for c in fc.check_format(PAPER, profile)}
    assert results["anonymity"].status == "fail"


def test_anonymity_passes_when_clean():
    clean = "## Abstract\nNo identity here.\n"
    profile = VenueProfile(name="X", anonymous=True)
    results = {c.name: c for c in fc.check_format(clean, profile)}
    assert results["anonymity"].status == "pass"


def test_anonymity_not_checked_when_venue_is_not_blind():
    profile = VenueProfile(name="X", anonymous=False)
    names = [c.name for c in fc.check_format(PAPER, profile)]
    assert "anonymity" not in names


def test_citation_style_is_always_unknown():
    checks = fc.check_format(PAPER, VenueProfile(name="X"))
    assert [c.status for c in checks if c.name == "citation style"] == ["unknown"]


def test_fit_score_ignores_unknown_checks():
    checks = [
        fc.Check("a", "pass", ""),
        fc.Check("b", "fail", ""),
        fc.Check("c", "unknown", ""),
    ]
    assert fc.fit_score(checks) == 0.5
    assert fc.fit_score([fc.Check("c", "unknown", "")]) is None


def test_text_output_includes_format_report():
    from peersight import main

    review = {
        "summary": "S",
        "strengths": "A",
        "weaknesses": "B",
        "recommendation": "Accept",
        "format_report": fc.report_to_dict(
            fc.check_format(PAPER, VenueProfile(name="X", required_sections=["Ethics"]))
        ),
    }
    text = main.format_review_dict_to_text(review)
    assert "## Venue Format Checks" in text
    assert "section: Ethics: fail" in text
