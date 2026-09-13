import csv

import pytest

from peersight import batch

REVIEW = {
    "summary": "S.",
    "strengths": "G.",
    "weaknesses": "W.",
    "recommendation": "Accept",
}


def fake_review(paper_path, **kwargs):
    if "bad" in paper_path:
        raise RuntimeError("model unavailable")
    if "empty" in paper_path:
        return False, None
    return True, dict(REVIEW)


@pytest.fixture
def folder(tmp_path):
    src = tmp_path / "papers"
    src.mkdir()
    (src / "a.txt").write_text("A paper.")
    (src / "bad.txt").write_text("x")
    (src / "empty.tex").write_text("x")
    (src / "notes.md").write_text("ignored")
    (src / "sub").mkdir()
    (src / "sub" / "hidden.txt").write_text("ignored")
    return src


def test_list_papers_filters_and_sorts(folder):
    names = [p.name for p in batch.list_papers(str(folder))]
    assert names == ["a.txt", "bad.txt", "empty.tex"]


def test_batch_continues_after_failures_and_writes_summary(folder, tmp_path):
    out = tmp_path / "out"
    rows = batch.run_batch(str(folder), str(out), review_fn=fake_review)
    by_file = {r["file"]: r for r in rows}
    assert by_file["a.txt"]["status"] == "ok"
    assert by_file["a.txt"]["recommendation"] == "Accept"
    assert (out / "a.txt.review.txt").exists()
    assert by_file["bad.txt"]["status"] == "failed"
    assert "model unavailable" in by_file["bad.txt"]["error"]
    assert by_file["empty.tex"]["status"] == "failed"
    with open(out / "summary.csv", encoding="utf-8") as fh:
        assert len(list(csv.DictReader(fh))) == 3


def test_json_output_when_requested(folder, tmp_path):
    out = tmp_path / "out"
    batch.run_batch(str(folder), str(out), as_json=True, review_fn=fake_review)
    assert (out / "a.txt.review.json").exists()


def test_missing_folder_raises(tmp_path):
    with pytest.raises(ValueError):
        batch.list_papers(str(tmp_path / "nope"))
