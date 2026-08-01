from peersight import verification as v

PAPER = """Intro paragraph.

We report that the “model   reduces error” by 12% on the test set.

The method is simple: it uses two layers.
"""


def test_normalise_unifies_case_quotes_and_whitespace():
    assert v.normalise("  The “Model”  — Reduces   ") == 'the "model" - reduces'


def test_quoted_spans_found_in_both_quote_styles():
    text = 'The claim "it uses two layers" is clear. Also “reduces error by 12%” holds.'
    assert v.quoted_spans(text) == ["it uses two layers", "reduces error by 12%"]


def test_check_quotes_matches_paper_text_ignoring_case_and_spacing():
    results = v.check_quotes(
        'He writes "MODEL reduces error" and "invented sentence here".', PAPER
    )
    assert [r["found"] for r in results] == [True, False]


def test_short_quotes_are_ignored():
    assert v.quoted_spans('It says "yes" and "no".') == []


def test_build_report_counts_and_markers():
    report = v.build_report(
        'See [¶2] and [¶9]. "uses two layers" is in [¶3].', PAPER, 3
    )
    assert report["quotes_checked"] == 1
    assert report["quotes_not_found"] == 0
    assert report["invalid_markers"] == [9]
