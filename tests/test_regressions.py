"""Regression tests for bugs fixed in v0.2."""

from peersight import utils


def test_write_text_file_bare_filename(tmp_path, monkeypatch):
    """Saving to a bare filename (no directory) must not crash (issue #6)."""
    monkeypatch.chdir(tmp_path)
    assert utils.write_text_file("review.md", "hello") is True
    assert (tmp_path / "review.md").read_text(encoding="utf-8") == "hello"


def test_find_dotenv_explicit_env_var_wins(tmp_path, monkeypatch):
    """PEERSIGHT_ENV takes precedence over the working directory (issue #7)."""
    from peersight import config

    explicit = tmp_path / "custom.env"
    explicit.write_text("OLLAMA_MODEL=x\n", encoding="utf-8")
    (tmp_path / ".env").write_text("OLLAMA_MODEL=y\n", encoding="utf-8")
    monkeypatch.setenv("PEERSIGHT_ENV", str(explicit))
    monkeypatch.chdir(tmp_path)
    assert config._find_dotenv() == str(explicit.resolve())


def test_find_dotenv_uses_cwd_when_no_explicit(tmp_path, monkeypatch):
    """Without PEERSIGHT_ENV, a .env in the current directory is used (issue #7)."""
    from peersight import config

    monkeypatch.delenv("PEERSIGHT_ENV", raising=False)
    (tmp_path / ".env").write_text("OLLAMA_MODEL=y\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert config._find_dotenv() == str((tmp_path / ".env").resolve())


def test_parse_rejects_unknown_recommendation():
    """An unknown recommendation value must fail validation (issue #8)."""
    from peersight import parser

    text = (
        "## Summary\nA good paper.\n## Strengths\nClear.\n"
        "## Weaknesses / Areas for Improvement\nSmall sample.\n"
        "## Recommendation\nMaybe Accept?"
    )
    assert parser.parse_review_text(text) is None
