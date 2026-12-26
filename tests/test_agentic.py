"""Tests for the bounded agent loop (agentic.py). The model is a scripted fake."""

import json

from peersight import agentic

PAPER = (
    "[¶1] We propose a graph method for protein folding.\n\n"
    "[¶2] The experiments use a single small dataset.\n\n"
    "[¶3] Related work covers sequence models."
)


def scripted(replies):
    """Returns an ask() that yields the given replies in order, then None."""
    items = list(replies)

    def ask(prompt):
        return json.dumps(items.pop(0)) if items else None

    return ask


def test_split_weaknesses_numbered_bulleted_and_paragraphs():
    assert agentic.split_weaknesses("1. First\n2. Second") == ["First", "Second"]
    assert agentic.split_weaknesses("- A\n- B") == ["A", "B"]
    assert agentic.split_weaknesses("Para one.\n\nPara two.") == [
        "Para one.",
        "Para two.",
    ]
    assert agentic.split_weaknesses("") == []


def test_find_in_paper_ranks_by_word_overlap():
    hits = agentic.find_in_paper(PAPER, "single small dataset")
    assert hits[0]["id"] == "¶2"
    assert hits[0]["type"] == "paper"


def test_find_in_paper_no_words_returns_nothing():
    assert agentic.find_in_paper(PAPER, "a an") == []


def test_parse_decision_validates_actions():
    assert (
        agentic.parse_decision('{"action": "decide", "decision": "keep"}') is not None
    )
    assert agentic.parse_decision('{"action": "decide", "decision": "maybe"}') is None
    assert agentic.parse_decision('{"action": "decide", "decision": "revise"}') is None
    assert agentic.parse_decision('{"action": "fly"}') is None
    assert agentic.parse_decision("not json") is None
    assert agentic.parse_decision(None) is None


def test_keep_after_paper_search_records_evidence_and_citation():
    ask = scripted(
        [
            {"action": "search_paper", "query": "single small dataset"},
            {
                "action": "decide",
                "decision": "keep",
                "reason": "Confirmed.",
                "evidence_ids": ["¶2"],
            },
        ]
    )
    result = agentic.run(
        ["The dataset is small."],
        numbered_paper=PAPER,
        ask=ask,
        limits=agentic.LoopLimits(),
    )
    item = result["items"][0]
    assert item["status"] == "decided"
    assert item["decision"] == "keep"
    assert item["cited"] == ["¶2"]
    assert any(e["id"] == "¶2" for e in item["evidence"])
    assert result["weaknesses"] == "1. The dataset is small."


def test_drop_removes_weakness_from_output():
    ask = scripted(
        [{"action": "decide", "decision": "drop", "reason": "Not a weakness."}]
    )
    result = agentic.run(
        ["A", "B"], numbered_paper=PAPER, ask=ask, limits=agentic.LoopLimits()
    )
    assert result["items"][0]["decision"] == "drop"
    assert result["weaknesses"] == "1. B"


def test_revise_uses_revised_text():
    ask = scripted(
        [
            {
                "action": "decide",
                "decision": "revise",
                "revised": "Only one dataset is used.",
                "reason": "x",
            }
        ]
    )
    result = agentic.run(
        ["Too many data sets"],
        numbered_paper=PAPER,
        ask=ask,
        limits=agentic.LoopLimits(),
    )
    assert result["weaknesses"] == "1. Only one dataset is used."


def test_step_limit_keeps_weakness_and_marks_it():
    ask = scripted([{"action": "search_paper", "query": "dataset"}] * 10)
    limits = agentic.LoopLimits(max_steps=2)
    result = agentic.run(["Weak claim"], numbered_paper=PAPER, ask=ask, limits=limits)
    item = result["items"][0]
    assert item["status"] == "limit_reached"
    assert item["steps"] == 2
    assert item["text"] == "Weak claim"


def test_token_limit_stops_the_loop():
    ask = scripted([{"action": "search_paper", "query": "dataset"}] * 50)
    limits = agentic.LoopLimits(max_steps=4, max_tokens=1)
    result = agentic.run(["One", "Two"], numbered_paper=PAPER, ask=ask, limits=limits)
    assert [i["status"] for i in result["items"]] == ["limit_reached", "not_checked"]
    assert result["weaknesses"] == "1. One\n2. Two"


def test_literature_is_not_used_unless_enabled(monkeypatch):
    calls = []
    monkeypatch.setattr(
        agentic.literature, "search", lambda *a, **k: calls.append(a) or []
    )
    ask = scripted(
        [
            {"action": "search_literature", "query": "graph folding"},
            {"action": "decide", "decision": "keep", "reason": "ok"},
        ]
    )
    agentic.run(["x"], numbered_paper=PAPER, ask=ask, limits=agentic.LoopLimits())
    assert calls == []


def test_literature_search_adds_evidence_when_enabled(monkeypatch):
    found = [{"title": "Prior work", "year": "2020", "url": "u", "source": "arxiv"}]
    monkeypatch.setattr(agentic.literature, "search", lambda *a, **k: list(found))
    ask = scripted(
        [
            {"action": "search_literature", "query": "graph folding"},
            {
                "action": "decide",
                "decision": "keep",
                "reason": "ok",
                "evidence_ids": ["Prior work"],
            },
        ]
    )
    limits = agentic.LoopLimits(literature_source="arxiv")
    result = agentic.run(["x"], numbered_paper=PAPER, ask=ask, limits=limits)
    item = result["items"][0]
    assert item["evidence"][0]["type"] == "literature"
    assert item["cited"] == ["Prior work"]


def test_invalid_replies_use_steps_then_stop():
    result = agentic.run(
        ["x"],
        numbered_paper=PAPER,
        ask=lambda prompt: "garbage",
        limits=agentic.LoopLimits(max_steps=3),
    )
    assert result["items"][0]["status"] == "limit_reached"
    assert result["items"][0]["steps"] == 3
