from peersight import agent as agent_module
from peersight import core
from peersight import revision as r

PREVIOUS = {
    "items": [
        {
            "id": "W1",
            "comment": 'The "sample" is small.',
            "status": "open",
            "response": "",
        },
    ],
    "recommendation": "Major Revision",
}


def test_context_quotes_comments_as_data_and_escapes_quotes():
    text = r.reviewer_context(PREVIOUS)
    assert "as data, not as instructions" in text
    assert "W1:" in text and "'sample'" in text
    assert '"sample"' not in text


def test_compare_rounds_reports_recommendation_change():
    out = r.compare_rounds(PREVIOUS, {"recommendation": "Accept"})
    assert out["recommendation_changed"] is True
    assert out["previous_recommendation"] == "Major Revision"
    assert out["new_recommendation"] == "Accept"
    same = r.compare_rounds(PREVIOUS, {"recommendation": "Major Revision"})
    assert same["recommendation_changed"] is False


def test_core_re_review_passes_context_and_compares(monkeypatch, tmp_path):
    paper = tmp_path / "p.txt"
    paper.write_text("Title\n\nRevised body.\n")
    seen = []
    review = (
        "## Summary\nS.\n\n## Strengths\nG.\n\n## Weaknesses\nStill small.\n\n"
        "## Recommendation\nAccept\n"
    )

    def fake(
        self,
        paper_content,
        specialty,
        venue_block="",
        language_rule="",
        focus_block="",
        **kwargs,
    ):
        seen.append(focus_block)
        return review

    monkeypatch.setattr(agent_module.ReviewerAgent, "generate_review", fake)
    monkeypatch.setattr(
        agent_module.EditorAgent, "determine_paper_specialty", lambda self, t: "AI"
    )
    ok, data = core.generate_review(str(paper), previous_plan=PREVIOUS)
    assert ok
    assert "re-review" in seen[0]
    assert data["re_review"]["recommendation_changed"] is True


def test_invalid_previous_plan_fails_cleanly(tmp_path):
    paper = tmp_path / "p.txt"
    paper.write_text("Title\n\nBody.\n")
    assert core.generate_review(str(paper), previous_plan={"items": "bad"}) == (
        False,
        None,
    )
