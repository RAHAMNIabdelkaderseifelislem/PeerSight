"""Tests for long-paper chunking and condensing (v0.3, issue #3)."""

import pytest

from peersight import chunking, core


def test_split_keeps_all_words_and_respects_limit():
    text = "\n\n".join(f"Paragraph {i} " + "word " * 60 for i in range(20))
    chunks = chunking.split_into_chunks(text, max_chars=500)
    assert all(len(c) <= 500 for c in chunks)
    assert " ".join(text.split()) == " ".join(" ".join(chunks).split())


def test_split_handles_one_huge_paragraph():
    text = "x" * 2500
    chunks = chunking.split_into_chunks(text, max_chars=1000)
    assert len(chunks) == 3
    assert "".join(chunks) == text


def test_split_short_text_is_single_chunk():
    assert chunking.split_into_chunks("short paper", 1000) == ["short paper"]


def test_split_rejects_non_positive_limit():
    with pytest.raises(ValueError):
        chunking.split_into_chunks("abc", 0)


def test_build_review_input_short_paper_unchanged():
    calls = []
    text, condensed = core.build_review_input(
        "tiny paper", 1000, summarize=lambda *a: calls.append(a) or "n"
    )
    assert text == "tiny paper"
    assert condensed is False
    assert calls == []


def test_build_review_input_condenses_every_section():
    paper = "\n\n".join(f"Section {i}. " + "detail " * 80 for i in range(12))
    seen = []

    def summarize(section, index, total):
        seen.append((index, total))
        return f"notes for {index}"

    text, condensed = core.build_review_input(paper, 1500, summarize=summarize)
    assert condensed is True
    assert len(text) <= 1500
    total = seen[0][1]
    assert [i for i, _ in seen] == list(range(1, total + 1))
    assert "notes for 1" in text
    assert "[Opening section, verbatim]" in text


def test_build_review_input_marks_missing_notes():
    paper = "\n\n".join("y" * 600 for _ in range(4))
    text, _ = core.build_review_input(paper, 1000, summarize=lambda *a: None)
    assert "(notes unavailable for this section)" in text
    assert text.count("[Section ") == 4


def test_build_review_input_never_drops_a_section():
    """Long notes are shortened (and marked), never cut off the end."""
    paper = "\n\n".join(f"Part {i}. " + "word " * 400 for i in range(10))
    result = core.build_review_input_detailed(
        paper, 4000, summarize=lambda t, i, n: "N" * 2000
    )
    assert result.condensed is True
    assert len(result.text) <= 4000
    for index in range(1, result.sections + 1):
        assert f"[Section {index} of {result.sections} notes]" in result.text
    assert result.shortened_sections > 0
    assert "[notes shortened to fit]" in result.text


def test_build_review_input_refuses_impossible_budget():
    """If the scaffolding does not fit, raise instead of cutting the text."""
    paper = "\n\n".join("y" * 600 for _ in range(4))
    with pytest.raises(ValueError):
        core.build_review_input_detailed(paper, 700, summarize=lambda *a: None)
