import json

import pytest

from peersight import config, providers


class FakeResponse:
    def __init__(self, status, payload=None, headers=None):
        self.status_code = status
        self._payload = payload or {}
        self.headers = headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests

            err = requests.exceptions.HTTPError(f"{self.status_code}")
            err.response = self
            raise err

    def json(self):
        return self._payload


OK_PAYLOAD = {
    "choices": [{"message": {"content": "hello"}}],
    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
}


@pytest.fixture(autouse=True)
def reset_state(monkeypatch):
    monkeypatch.setattr(providers.time, "sleep", lambda s: None)
    providers.USAGE_LOG.clear()
    for k in providers.USAGE_TOTALS:
        providers.USAGE_TOTALS[k] = 0
    monkeypatch.setattr(config, "PEERSIGHT_TPM_LIMIT", 0)


def make_provider():
    return providers.OpenAICompatibleProvider(
        base_url="https://example.test/v1", api_key="k"
    )


def test_request_sends_max_tokens_and_records_usage(monkeypatch):
    sent = {}

    def fake_post(url, headers, data, timeout):
        sent["body"] = json.loads(data)
        return FakeResponse(200, OK_PAYLOAD)

    monkeypatch.setattr(providers.requests, "post", fake_post)
    assert make_provider().generate("hi", model="m") == "hello"
    assert sent["body"]["max_tokens"] == config.PEERSIGHT_MAX_TOKENS
    assert providers.USAGE_TOTALS == {"prompt": 10, "completion": 5, "total": 15}


def test_429_is_retried_then_succeeds(monkeypatch):
    responses = [
        FakeResponse(429, headers={"retry-after": "2"}),
        FakeResponse(200, OK_PAYLOAD),
    ]
    waits = []
    monkeypatch.setattr(providers.requests, "post", lambda *a, **k: responses.pop(0))
    monkeypatch.setattr(providers.time, "sleep", lambda s: waits.append(s))
    assert make_provider().generate("hi", model="m") == "hello"
    assert waits == [2.0]


def test_429_gives_up_after_retries(monkeypatch):
    monkeypatch.setattr(providers.requests, "post", lambda *a, **k: FakeResponse(429))
    with pytest.raises(providers.ProviderError) as info:
        make_provider().generate("hi", model="m")
    assert info.value.status_code == 429


def test_pacing_waits_when_window_is_full(monkeypatch):
    monkeypatch.setattr(config, "PEERSIGHT_TPM_LIMIT", 1000)
    now = providers.time.monotonic()
    providers.USAGE_LOG.append((now, 900))
    waits = []
    monkeypatch.setattr(
        providers.time,
        "sleep",
        lambda s: (waits.append(s), providers.USAGE_LOG.clear()),
    )
    providers._pace(500)
    assert waits and waits[0] >= 1.0


def test_pacing_off_by_default_does_not_sleep(monkeypatch):
    waits = []
    monkeypatch.setattr(providers.time, "sleep", lambda s: waits.append(s))
    providers.USAGE_LOG.append((providers.time.monotonic(), 10**9))
    providers._pace(10**9)
    assert waits == []
