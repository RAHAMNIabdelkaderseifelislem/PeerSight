import pytest

from peersight import agent as agent_module
from peersight import core, personas


def test_panel_names_are_ordered_and_bounded():
    assert personas.panel_names(1) == ["general"]
    assert personas.panel_names(3) == ["general", "methodology", "significance"]
    with pytest.raises(ValueError):
        personas.panel_names(0)
    with pytest.raises(ValueError):
        personas.panel_names(5)
    with pytest.raises(ValueError):
        personas.panel_names(True)


def test_focus_block_is_empty_for_default_reviewer():
    assert personas.focus_block("general") == ""
    assert "methodology" in personas.focus_block("methodology")
    with pytest.raises(ValueError):
        personas.focus_block("unknown")


def test_single_reviewer_output_has_no_panel(monkeypatch, tmp_path):
    paper = tmp_path / "p.txt"
    paper.write_text("Title\n\nBody text of the paper.\n")
    calls = []

    def fake_generate(
        self,
        paper_content,
        specialty,
        venue_block="",
        language_rule="",
        focus_block="",
        **kwargs,
    ):
        calls.append(focus_block)
        return REVIEW

    monkeypatch.setattr(agent_module.ReviewerAgent, "generate_review", fake_generate)
    monkeypatch.setattr(
        agent_module.EditorAgent, "determine_paper_specialty", lambda self, t: "AI"
    )
    ok, data = core.generate_review(str(paper), reviewers=1)
    assert ok and isinstance(data, dict)
    assert "panel" not in data
    assert calls == [""]


def test_panel_runs_each_persona_and_records_entries(monkeypatch, tmp_path):
    paper = tmp_path / "p.txt"
    paper.write_text("Title\n\nBody text of the paper.\n")
    calls = []

    def fake_generate(
        self,
        paper_content,
        specialty,
        venue_block="",
        language_rule="",
        focus_block="",
        **kwargs,
    ):
        calls.append(focus_block)
        return REVIEW

    monkeypatch.setattr(agent_module.ReviewerAgent, "generate_review", fake_generate)
    monkeypatch.setattr(
        agent_module.EditorAgent, "determine_paper_specialty", lambda self, t: "AI"
    )
    ok, data = core.generate_review(str(paper), reviewers=3)
    assert ok
    assert [e["persona"] for e in data["panel"]] == [
        "general",
        "methodology",
        "significance",
    ]
    assert all(e["parsed"] for e in data["panel"])
    assert len(calls) == 3 and "methodology" in calls[1]


def test_invalid_reviewer_count_fails_cleanly(tmp_path):
    paper = tmp_path / "p.txt"
    paper.write_text("Title\n\nBody.\n")
    assert core.generate_review(str(paper), reviewers=9) == (False, None)


REVIEW = """## Summary
The paper studies a thing.

## Strengths
Clear writing.

## Weaknesses
Small sample.

## Recommendation
Minor Revision
"""


def test_verification_report_is_attached_and_rendered(monkeypatch, tmp_path):
    from peersight import main as main_module

    paper = tmp_path / "p.txt"
    paper.write_text('Title\n\nThe method uses "two stacked layers" for speed.\n')
    review = REVIEW.replace(
        "Small sample.", 'Quote "a sentence the paper never says" [¶7].'
    )
    monkeypatch.setattr(
        agent_module.ReviewerAgent, "generate_review", lambda self, *a, **k: review
    )
    monkeypatch.setattr(
        agent_module.EditorAgent, "determine_paper_specialty", lambda self, t: "AI"
    )
    ok, data = core.generate_review(str(paper))
    assert ok
    assert data["verification"]["quotes_not_found"] == 1
    assert data["verification"]["invalid_markers"] == [7]
    text = main_module.format_review_dict_to_text(data)
    assert "## Verification" in text
    assert "1 not found word for word" in text


def test_citation_and_novelty_sections_in_text_output(monkeypatch, tmp_path):
    from peersight import main as main_module

    paper = tmp_path / "p.txt"
    paper.write_text(
        "Title\n\nWe follow Jones et al., 2020 here.\n\n"
        "To the best of our knowledge this is novel.\n\n"
        "References\n\nSmith, J. (2019). A paper.\n"
    )
    related = tmp_path / "rel.txt"
    related.write_text("Title\n")
    monkeypatch.setattr(
        agent_module.ReviewerAgent, "generate_review", lambda self, *a, **k: REVIEW
    )
    monkeypatch.setattr(
        agent_module.EditorAgent, "determine_paper_specialty", lambda self, t: "AI"
    )
    ok, data = core.generate_review(
        str(paper), check_citations_flag=True, related_file=str(related)
    )
    assert ok
    assert data["citation_checks"]["unmatched_citations"] == ["Jones, 2020"]
    assert data["novelty"]["overlaps"][0]["related"] == "Title"
    text = main_module.format_review_dict_to_text(data)
    assert "## Citation Checks" in text and "## Novelty Checks" in text
    assert "Jones, 2020" in text


def test_missing_related_file_fails_cleanly(tmp_path):
    paper = tmp_path / "p.txt"
    paper.write_text("Title\n\nBody.\n")
    assert core.generate_review(
        str(paper), related_file=str(tmp_path / "nope.txt")
    ) == (False, None)


def test_build_plan_flag_adds_revision_plan(monkeypatch, tmp_path):
    paper = tmp_path / "p.txt"
    paper.write_text("Title\n\nBody text.\n")
    monkeypatch.setattr(
        agent_module.ReviewerAgent, "generate_review", lambda self, *a, **k: REVIEW
    )
    monkeypatch.setattr(
        agent_module.EditorAgent, "determine_paper_specialty", lambda self, t: "AI"
    )
    ok, data = core.generate_review(str(paper), build_plan_flag=True)
    assert ok
    assert [i["id"] for i in data["revision_plan"]["items"]]
    ok, data = core.generate_review(str(paper))
    assert "revision_plan" not in data
