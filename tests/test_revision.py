import json

import pytest

from peersight import revision as r

REVIEW = {
    "summary": "A paper.",
    "strengths": "Clear.",
    "weaknesses": "- The sample is small.\n- Baselines are missing.\n2. The claim in Section 3 is unclear.",
    "recommendation": "Major Revision",
}


def test_bullets_become_items_in_order():
    plan = r.build_plan(REVIEW)
    assert [i["id"] for i in plan["items"]] == ["W1", "W2", "W3"]
    assert plan["items"][1]["comment"] == "Baselines are missing."
    assert all(i["status"] == "open" for i in plan["items"])
    assert plan["recommendation"] == "Major Revision"


def test_sentences_used_when_no_bullets():
    items = r.split_items("The sample is small. Baselines are missing!")
    assert items == ["The sample is small.", "Baselines are missing!"]


def test_empty_weaknesses_give_empty_plan():
    assert r.build_plan({"weaknesses": ""})["items"] == []


def test_round_trip_through_json(tmp_path):
    plan = r.build_plan(REVIEW)
    path = tmp_path / "plan.json"
    r.save_plan(plan, str(path))
    assert r.load_plan(str(path)) == plan
    assert json.loads(path.read_text())["version"] == 1


def test_validate_rejects_bad_plans():
    with pytest.raises(ValueError):
        r.validate_plan({"items": "nope"})
    with pytest.raises(ValueError):
        r.validate_plan({"items": [{"id": "W1"}]})
    with pytest.raises(ValueError):
        r.validate_plan({"items": [{"id": "W1", "comment": "x", "status": "maybe"}]})


def test_plan_text_lists_each_item():
    text = r.plan_to_text(r.build_plan(REVIEW))
    assert "[open] W2: Baselines are missing." in text


def test_letter_quotes_comments_and_uses_placeholders_not_invented_changes():
    plan = r.build_plan(REVIEW)
    plan["items"][0]["response"] = "We added 20 participants (Section 4.2)."
    plan["items"][2]["status"] = "rebutted"
    letter = r.response_letter(plan, "My Paper")
    assert "Paper: My Paper" in letter
    assert "> The sample is small." in letter
    assert "We added 20 participants (Section 4.2)." in letter
    assert letter.count(r.PLACEHOLDER_CHANGE) == 1
    assert r.PLACEHOLDER_REBUTTAL in letter


def test_letter_without_title_uses_placeholder():
    assert "[TO AUTHORS: paper title]" in r.response_letter(r.build_plan(REVIEW))
