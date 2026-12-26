"""Tests for token budgeting and num_ctx (v0.3, issues #2 and #3)."""

from peersight import budget, config, llm_client


def test_estimate_tokens_rounds_up():
    assert budget.estimate_tokens("") == 0
    assert budget.estimate_tokens("abcd") == 1
    assert budget.estimate_tokens("abcde") == 2


def test_paper_char_budget_scales_with_context():
    small = budget.paper_char_budget(4096)
    large = budget.paper_char_budget(32768)
    assert large > small > 0


def test_paper_char_budget_has_minimum():
    assert (
        budget.paper_char_budget(10) == budget.MIN_PAPER_TOKENS * budget.CHARS_PER_TOKEN
    )


def test_query_ollama_sends_num_ctx(mocker, monkeypatch):
    """The context window is sent to Ollama in options (issue #2)."""
    monkeypatch.setattr(config, "OLLAMA_NUM_CTX", 16384)
    mock_post = mocker.patch("peersight.llm_client.requests.post")
    mock_post.return_value.json.return_value = {"response": "ok"}
    llm_client.query_ollama("hello")
    sent = mock_post.call_args.kwargs["data"]
    assert '"num_ctx": 16384' in sent


def test_query_ollama_num_ctx_override(mocker, monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_NUM_CTX", 16384)
    mock_post = mocker.patch("peersight.llm_client.requests.post")
    mock_post.return_value.json.return_value = {"response": "ok"}
    llm_client.query_ollama("hello", num_ctx=4096)
    assert '"num_ctx": 4096' in mock_post.call_args.kwargs["data"]
