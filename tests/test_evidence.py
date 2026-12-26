from peersight import evidence

PAPER = "Intro paragraph\nspans two lines.\n\n  Method paragraph.  \n\n\n\nResults paragraph."


def test_splits_on_blank_lines_and_ignores_extra_space():
    assert evidence.split_paragraphs(PAPER) == [
        "Intro paragraph\nspans two lines.",
        "Method paragraph.",
        "Results paragraph.",
    ]


def test_numbering_starts_at_one_and_keeps_paragraph_text():
    numbered = evidence.number_paragraphs(PAPER)
    assert numbered.startswith("[¶1] Intro paragraph")
    assert "[¶2] Method paragraph." in numbered
    assert numbered.endswith("[¶3] Results paragraph.")


def test_count_matches_numbering():
    assert evidence.count_paragraphs(PAPER) == 3
    assert evidence.count_paragraphs("   \n\n  ") == 0


def test_finds_cited_markers():
    review = "Claim in [¶2] is weak, see also [¶2] and [¶3]."
    assert evidence.find_cited_markers(review) == {2, 3}


def test_reports_markers_outside_the_paper():
    review = "Good [¶1]. Bad [¶9]. Also [¶0]."
    assert evidence.find_invalid_markers(review, paragraph_count=3) == [0, 9]


def test_no_markers_means_nothing_invalid():
    assert evidence.find_invalid_markers("No citations here.", 3) == []
