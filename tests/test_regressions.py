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


def test_parse_tolerates_heading_variants():
    """Case, bold headers, '#' level, colons and short names are accepted (issue #9)."""
    from peersight import parser

    text = (
        "# summary:\nGood work.\n\n"
        "**Strengths**\nClear writing.\n\n"
        "### Weaknesses\nSmall sample.\n\n"
        "## RECOMMENDATION\nMinor Revision"
    )
    parsed = parser.parse_review_text(text)
    assert parsed is not None
    assert parsed["summary"] == "Good work."
    assert parsed["strengths"] == "Clear writing."
    assert parsed["weaknesses"] == "Small sample."
    assert parsed["recommendation"] == "Minor Revision"


def test_parse_bold_sentence_is_not_a_header():
    """A bold-led sentence inside a section must not start a new section (issue #9)."""
    from peersight import parser

    text = (
        "## Summary\nA paper.\n## Strengths\nStrong.\n"
        "## Weaknesses / Areas for Improvement\n**Note**: the sample is small and this sentence is long enough to not look like a header at all, really.\n"
        "## Recommendation\nAccept"
    )
    parsed = parser.parse_review_text(text)
    assert parsed is not None
    assert "sample is small" in parsed["weaknesses"]


def test_think_block_inside_summary_is_removed():
    """Reasoning placed inside a section must not become review text (issue #5)."""
    from peersight import utils

    raw = (
        "## Summary\n<think>The user wants a review. Let me plan.</think>\n"
        "A solid paper.\n## Strengths\nClear.\n## Weaknesses / Areas for Improvement\nSmall.\n"
        "## Recommendation\nAccept\n"
    )
    cleaned = utils.clean_llm_output(raw)
    assert "<think>" not in cleaned
    assert "Let me plan" not in cleaned
    assert "A solid paper." in cleaned


def test_unclosed_think_block_does_not_eat_review():
    """An unclosed <think> is dropped only up to the Summary heading (issue #5)."""
    from peersight import utils

    raw = "<think>planning forever\n## Summary\nGood.\n## Strengths\nS\n## Weaknesses / Areas for Improvement\nW\n## Recommendation\nAccept"
    cleaned = utils.clean_llm_output(raw)
    assert cleaned.startswith("## Summary")
    assert "planning forever" not in cleaned


def test_specialty_output_strips_think_blocks():
    """Specialty output must not keep reasoning text (issue #14)."""
    from peersight import agent

    cleaned = agent.EditorAgent()._clean_specialty_response(
        "<think>hmm, is this ML?</think>computer science - machine learning"
    )
    assert "hmm" not in cleaned.lower()
    assert "Machine Learning" in cleaned


def test_valid_review_lines_are_not_truncated():
    """Prose starting with 'Okay, so', 'Note:' or 'step-by-step' is kept (issue #16)."""
    from peersight import utils

    raw = (
        "## Summary\nOkay, so the paper tackles a real problem.\n"
        "## Strengths\nThe step-by-step derivation is clear.\n"
        "## Weaknesses / Areas for Improvement\nNote: the baseline is weak.\n"
        "Okay, so the key issue is the baseline.\n"
        "## Recommendation\nMajor Revision\n"
    )
    cleaned = utils.clean_llm_output(raw)
    assert "Okay, so the paper tackles" in cleaned
    assert "step-by-step derivation" in cleaned
    assert "Note: the baseline is weak." in cleaned
    assert "Okay, so the key issue" in cleaned
    assert cleaned.endswith("Major Revision")


def test_fallback_clean_keeps_note_lines():
    """The no-recommendation fallback must not cut at 'Note:' lines (issue #16)."""
    from peersight import utils

    raw = "## Summary\nGood.\n## Strengths\nS.\nNote: weakness detail kept here.\n"
    cleaned = utils.clean_llm_output(raw)
    assert "Note: weakness detail kept here." in cleaned


def test_default_model_matches_documented_tag(monkeypatch):
    """The built-in default model must match the README/.env example (issue #10)."""
    import importlib

    from peersight import config

    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    importlib.reload(config)
    assert config.OLLAMA_MODEL == "llama3:latest"


def test_bad_numeric_env_value_does_not_crash(monkeypatch):
    """A non-numeric OLLAMA_TEMPERATURE falls back to the default (issue #20)."""
    import importlib

    from peersight import config

    monkeypatch.setenv("OLLAMA_TEMPERATURE", "notanumber")
    monkeypatch.setenv("OLLAMA_TOP_K", "many")
    importlib.reload(config)
    assert config.OLLAMA_TEMPERATURE == 0.7
    assert config.OLLAMA_TOP_K == -1
    monkeypatch.delenv("OLLAMA_TEMPERATURE")
    monkeypatch.delenv("OLLAMA_TOP_K")
    importlib.reload(config)


def test_http_error_reports_status_code(mocker, caplog):
    """HTTP status codes must be surfaced, not swallowed (issue #11)."""
    import logging

    import requests

    from peersight import llm_client

    response = mocker.Mock(status_code=404, text="model not found")
    mock_post = mocker.patch("peersight.llm_client.requests.post")
    mock_post.return_value.raise_for_status.side_effect = requests.exceptions.HTTPError(
        "404 Client Error", response=response
    )
    with caplog.at_level(logging.ERROR):
        assert llm_client.query_ollama("hello", model="missing:latest") is None
    assert "404" in caplog.text
    assert "ollama pull" in caplog.text


def test_timeout_is_configurable(mocker, monkeypatch):
    """The request timeout comes from config, not a hard-coded 120s (issue #12)."""
    from peersight import config, llm_client

    monkeypatch.setattr(config, "OLLAMA_TIMEOUT", 77)
    mock_post = mocker.patch("peersight.llm_client.requests.post")
    mock_post.return_value.json.return_value = {"response": "ok"}
    assert llm_client.query_ollama("hello") == "ok"
    assert mock_post.call_args.kwargs["timeout"] == 77


def test_default_verbosity_is_quiet():
    """Default CLI output shows warnings only; -v adds info (issue #19)."""
    import logging

    from peersight import main

    main.set_logging_level(0)
    assert logging.getLogger().getEffectiveLevel() == logging.WARNING
    main.set_logging_level(1)
    assert logging.getLogger().getEffectiveLevel() == logging.INFO
    main.set_logging_level(2)
    assert logging.getLogger().getEffectiveLevel() == logging.DEBUG
    main.set_logging_level(0)


def test_reference_section_stops_at_appendix_heading():
    """References must not absorb an appendix (issue #18)."""
    from peersight import parser

    paper = (
        "Intro text.\n\nReferences\n"
        "[1] Smith, J. (2020). A useful paper. Journal of Things, 1(2), 3-4.\n"
        "[2] Doe, A. (2019). Another paper. Proceedings of Stuff.\n\n"
        "Appendix A\n"
        "Proof details that are not references.\n"
    )
    section = parser.find_reference_section(paper)
    assert section is not None
    assert "Proof details" not in section
    refs = parser.extract_references_from_text(section)
    assert len(refs) == 2


def test_reference_section_without_appendix_is_unchanged():
    from peersight import parser

    paper = "Intro.\n\nReferences\n[1] Smith, J. (2020). A useful paper.\n"
    section = parser.find_reference_section(paper)
    assert "Smith, J." in section


# ----- v1.1.2 regression: --venue-file without --check-references ------------

PARSEABLE_REVIEW = """## Summary
The paper studies a thing.

## Strengths
Clear writing.

## Weaknesses
Small sample.

## Recommendation
Minor Revision
"""


def _stub_llm(monkeypatch):
    """Replaces only the model calls. The rest of the pipeline runs for real."""
    from peersight import agent as agent_module

    monkeypatch.setattr(
        agent_module.ReviewerAgent,
        "generate_review",
        lambda self, *a, **k: PARSEABLE_REVIEW,
    )
    monkeypatch.setattr(
        agent_module.EditorAgent,
        "determine_paper_specialty",
        lambda self, text: "NLP",
    )


def test_venue_file_without_check_references_completes(monkeypatch, tmp_path):
    """Regression: --venue-file alone raised UnboundLocalError (checks)."""
    from peersight import core

    _stub_llm(monkeypatch)
    paper = tmp_path / "paper.txt"
    paper.write_text("Title\n\nBody of the paper.\n", encoding="utf-8")
    venue = tmp_path / "venue.txt"
    venue.write_text("Name: Workshop X\nPage limit: 6\n", encoding="utf-8")

    ok, data = core.generate_review(
        str(paper), venue_file=str(venue), check_references=False
    )
    assert ok is True
    assert data["recommendation"] == "Minor Revision"
    assert "format_report" in data
    assert "reference_checks" not in data


def test_venue_file_api_completes(monkeypatch, tmp_path):
    from peersight import api

    _stub_llm(monkeypatch)
    paper = tmp_path / "paper.txt"
    paper.write_text("Title\n\nBody of the paper.\n", encoding="utf-8")
    venue = tmp_path / "venue.txt"
    venue.write_text("Name: Workshop X\n", encoding="utf-8")

    result = api.review(str(paper), venue_file=str(venue))
    assert result["parsed"] is True
    assert result["recommendation"] == "Minor Revision"


def test_venue_file_cli_completes(monkeypatch, tmp_path, capsys):
    import sys

    from peersight import main

    _stub_llm(monkeypatch)
    paper = tmp_path / "paper.txt"
    paper.write_text("Title\n\nBody of the paper.\n", encoding="utf-8")
    venue = tmp_path / "venue.txt"
    venue.write_text("Name: Workshop X\n", encoding="utf-8")
    out = tmp_path / "review.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "peersight",
            str(paper),
            "--venue-file",
            str(venue),
            "--json",
            "-o",
            str(out),
        ],
    )
    try:
        main.run()
    except SystemExit as exc:  # the CLI may exit with 0 on success
        assert exc.code in (0, None)
    assert out.exists()
    assert "Minor Revision" in out.read_text(encoding="utf-8")


def test_venue_file_web_completes(monkeypatch):
    import threading
    import time

    from tests.test_web import as_json, call

    from peersight import web

    _stub_llm(monkeypatch)
    srv = web.make_server("127.0.0.1", 0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        status, _, raw = call(
            base,
            "POST",
            "/api/reviews",
            {
                "text": "Body of the paper.",
                "venue": "Name: Workshop X\n",
                "check_references": False,
                "provider": "ollama",
            },
        )
        assert status == 202, raw
        job_id = as_json(raw)["id"]
        job = None
        deadline = time.time() + 10
        while time.time() < deadline:
            _, _, body = call(base, "GET", f"/api/reviews/{job_id}")
            job = as_json(body)
            if job["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        assert job is not None
        assert job["status"] == "done", job
        assert job["result"]["recommendation"] == "Minor Revision"
    finally:
        srv.shutdown()
        srv.server_close()
