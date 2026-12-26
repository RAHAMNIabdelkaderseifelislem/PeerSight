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
    paper = "\n\n".join("y" * 400 for _ in range(4))
    text, _ = core.build_review_input(paper, 700, summarize=lambda *a: None)
    assert "(notes unavailable for this section)" in text
