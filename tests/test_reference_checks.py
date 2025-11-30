from peersight import reference_checks as rc


def test_well_formed_reference_has_no_issues():
    check = rc.check_reference(
        "Smith, J. (2020). A useful study. Journal of Things, 1(2), 3-4. doi:10.1000/xyz123"
    )
    assert check.ok


def test_missing_year_is_flagged():
    check = rc.check_reference("Smith, J. A useful study with no date given.")
    assert not check.ok
    assert any("year" in issue for issue in check.issues)


def test_missing_author_is_flagged():
    check = rc.check_reference(
        "anonymous working paper published in 2019 without authors"
    )
    assert any("author" in issue for issue in check.issues)


def test_malformed_doi_is_flagged():
    check = rc.check_reference("Doe, A. (2018). Title. https://doi.org/nonsense-value")
    assert any("DOI" in issue for issue in check.issues)


def test_summary_and_text_output():
    checks = rc.check_references(
        [
            "Smith, J. (2020). A useful study. Journal of Things.",
            "no year and no author in this line at all",
        ]
    )
    assert rc.summarize(checks) == {"total": 2, "flagged": 1, "passed": 1}
    text = rc.format_checks_text(checks)
    assert "2 references checked" in text
    assert "[2]" in text and "[1]" not in text.split("\n", 1)[1]


def test_empty_list_message():
    assert "No references were extracted" in rc.format_checks_text([])


def test_review_text_includes_reference_section_when_checked():
    from peersight import main

    review = {
        "summary": "S",
        "strengths": "A",
        "weaknesses": "B",
        "recommendation": "Accept",
        "reference_checks": [
            rc.check_reference("Smith, J. (2020). A useful study.").to_dict(),
            rc.check_reference("no year and no author in this line at all").to_dict(),
        ],
    }
    text = main.format_review_dict_to_text(review)
    assert "## Reference Checks" in text
    assert "structure only" in text
    assert "[2]" in text and "no publication year found" in text


def test_review_text_has_no_reference_section_by_default():
    from peersight import main

    review = {
        "summary": "S",
        "strengths": "A",
        "weaknesses": "B",
        "recommendation": "Accept",
    }
    assert "Reference Checks" not in main.format_review_dict_to_text(review)
