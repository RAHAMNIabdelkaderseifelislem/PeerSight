from peersight import citations, novelty

PAPER = """My Method for Sparse Graphs

We follow Smith et al., 2019 and extend (Jones, 2020). In 2021 we showed it.
To the best of our knowledge, this is the first method for sparse graphs. Unlike prior work, we propose a new approach.

References

Smith, J. (2019). A paper. Journal.
Lee, K. (2018). Other. Conf.
"""


def test_extract_citations_skips_non_author_words_and_dedupes():
    body = "As shown by Smith et al., 2019 and (Smith, 2019). In 2021 Jones, 2020 agreed. Published 2022."
    assert citations.extract_citations(body) == [("Smith", "2019"), ("Jones", "2020")]


def test_check_citations_reports_unmatched_and_uncited():
    report = citations.check_citations(PAPER)
    assert report["in_text_citations"] == 2
    assert report["unmatched_citations"] == ["Jones, 2020"]
    assert len(report["uncited_references"]) == 1
    assert "Lee" in report["uncited_references"][0]
    assert "not checked against any database" in report["method"]


def test_check_citations_without_reference_section():
    report = citations.check_citations("Just text (Smith, 2019) with no list.")
    assert report["reference_section_found"] is False
    assert report["references"] == 0


def test_novelty_claims_are_listed_with_markers():
    claims = novelty.novelty_claims(PAPER)
    assert len(claims) >= 2
    assert all(isinstance(c["marker"], int) for c in claims)
    assert any("first method" in c["sentence"] for c in claims)


def test_title_overlap_flags_near_duplicates_only():
    title = "Sparse Graph Methods for Review"
    hits = novelty.title_overlap(
        title, ["Sparse Graph Methods for Review Tasks", "Protein Folding"]
    )
    assert [h["related"] for h in hits] == ["Sparse Graph Methods for Review Tasks"]


def test_novelty_report_is_never_marked_verified():
    report = novelty.build_report(PAPER)
    assert report["claim_status"].startswith("not verified")
    assert "overlaps" not in report
