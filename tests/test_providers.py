"""Tests for the provider layer (v0.3)."""

import json

import pytest
import requests

from peersight import config, providers


def _ok_response(mocker, content):
    response = mocker.Mock(status_code=200)
    response.json.return_value = {"choices": [{"message": {"content": content}}]}
    return response


def test_openai_provider_sends_expected_request(mocker):
    mock_post = mocker.patch(
        "peersight.providers.requests.post",
        return_value=_ok_response(mocker, "  Review text  "),
    )
    provider = providers.OpenAICompatibleProvider(
        base_url="https://api.example.test/v1/", api_key="test-key"
    )
    text = provider.generate(
        "hello", model="m1", temperature=0.2, top_p=0.9, timeout=30
    )

    assert text == "Review text"
    url = mock_post.call_args.args[0]
    assert url == "https://api.example.test/v1/chat/completions"
    assert mock_post.call_args.kwargs["headers"]["Authorization"] == "Bearer test-key"
    body = json.loads(mock_post.call_args.kwargs["data"])
    assert body["model"] == "m1"
    assert body["messages"] == [{"role": "user", "content": "hello"}]
    assert body["temperature"] == 0.2
    assert body["top_p"] == 0.9


def test_openai_provider_requires_key():
    with pytest.raises(providers.ProviderError, match="No API key"):
        providers.OpenAICompatibleProvider(base_url="https://x", api_key="").generate(
            "hi", model="m"
        )


def test_openai_provider_reports_http_status(mocker):
    response = mocker.Mock(status_code=401)
    mocker.patch(
        "peersight.providers.requests.post",
        side_effect=requests.exceptions.HTTPError("401", response=response),
    )
    provider = providers.OpenAICompatibleProvider(base_url="https://x", api_key="k")
    with pytest.raises(providers.ProviderError) as info:
        provider.generate("hi", model="m")
    assert info.value.status_code == 401
    assert "k" not in str(info.value).split()  # the key itself is never echoed


def test_generate_returns_none_on_failure(mocker):
    mocker.patch(
        "peersight.providers.requests.post",
        side_effect=requests.exceptions.ConnectionError("down"),
    )
    assert providers.generate("hi", provider="openai", model="m", api_url=None) is None


def test_unknown_provider_is_rejected():
    with pytest.raises(providers.ProviderError, match="Unknown provider"):
        providers.get_provider("nope")


def test_generate_uses_ollama_by_default(mocker):
    mock_query = mocker.patch(
        "peersight.llm_client.query_ollama", return_value="ollama text"
    )
    assert (
        providers.generate("hi", provider="ollama", model="llama3:latest")
        == "ollama text"
    )
    assert mock_query.call_args.kwargs["model"] == "llama3:latest"


def test_non_ollama_provider_needs_a_model(monkeypatch):
    monkeypatch.setattr(config, "PEERSIGHT_MODEL", None)
    assert providers.generate("hi", provider="openai", api_url=None, model=None) is None


def test_anthropic_provider_sends_expected_request(mocker):
    response = mocker.Mock(status_code=200)
    response.json.return_value = {
        "content": [{"type": "text", "text": "Anthropic review"}],
    }
    mock_post = mocker.patch("peersight.providers.requests.post", return_value=response)
    provider = providers.AnthropicProvider(
        base_url="https://api.example.test/v1", api_key="ant-key"
    )
    text = provider.generate("hello", model="claude-test", temperature=0.1, top_p=0.9)

    assert text == "Anthropic review"
    assert mock_post.call_args.args[0] == "https://api.example.test/v1/messages"
    headers = mock_post.call_args.kwargs["headers"]
    assert headers["x-api-key"] == "ant-key"
    assert headers["anthropic-version"] == providers.AnthropicProvider.API_VERSION
    body = json.loads(mock_post.call_args.kwargs["data"])
    assert body["model"] == "claude-test"
    assert body["max_tokens"] == config.PEERSIGHT_MAX_TOKENS
    assert body["temperature"] == 0.1
    assert "top_p" not in body


def test_anthropic_provider_requires_key():
    with pytest.raises(providers.ProviderError, match="ANTHROPIC_API_KEY"):
        providers.AnthropicProvider(base_url="https://x", api_key="").generate(
            "hi", model="m"
        )


def test_anthropic_provider_rejects_empty_text(mocker):
    response = mocker.Mock(status_code=200)
    response.json.return_value = {"content": [{"type": "tool_use"}]}
    mocker.patch("peersight.providers.requests.post", return_value=response)
    with pytest.raises(providers.ProviderError, match="no text"):
        providers.AnthropicProvider(base_url="https://x", api_key="k").generate(
            "hi", model="m"
        )


def test_anthropic_is_registered():
    assert "anthropic" in providers.PROVIDERS
