"""Regression tests for bugs fixed in v0.2."""

from peersight import utils


def test_write_text_file_bare_filename(tmp_path, monkeypatch):
    """Saving to a bare filename (no directory) must not crash (issue #6)."""
    monkeypatch.chdir(tmp_path)
    assert utils.write_text_file("review.md", "hello") is True
    assert (tmp_path / "review.md").read_text(encoding="utf-8") == "hello"
