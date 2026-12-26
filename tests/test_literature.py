"""Tests for literature search (literature.py). HTTP is mocked; no network."""

import requests

from peersight import literature, trace

ARXIV_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2401.00001v1</id>
    <published>2024-01-02T00:00:00Z</published>
    <title>A   Study of
      Things</title>
  </entry>
</feed>"""


class FakeResponse:
    def __init__(self, text="", data=None, status=200):
        self.text = text
        self._data = data
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self._data


def test_clean_query_removes_syntax_and_limits_length():
    assert literature.clean_query('say "hi" (now)!') == "say hi now"
    assert len(literature.clean_query("a" * 500)) == literature.MAX_QUERY_CHARS


def test_arxiv_parses_atom_and_normalises_title(monkeypatch):
    seen = {}

    def fake_get(url, params=None, timeout=None):
        seen["url"] = url
        seen["params"] = params
        return FakeResponse(text=ARXIV_XML)

    monkeypatch.setattr(literature.requests, "get", fake_get)
    results = literature.search("arxiv", "graph  learning", limit=2)
    assert "export.arxiv.org" in seen["url"]
    assert seen["params"]["max_results"] == 2
    assert results == [
        {
            "title": "A Study of Things",
            "year": "2024",
            "url": "http://arxiv.org/abs/2401.00001v1",
            "source": "arxiv",
        }
    ]


def test_semantic_scholar_parses_json(monkeypatch):
    data = {"data": [{"title": "Paper A", "year": 2021, "url": "https://s2/a"}]}
    monkeypatch.setattr(
        literature.requests, "get", lambda *a, **k: FakeResponse(data=data)
    )
    results = literature.search("semantic_scholar", "topic")
    assert results == [
        {
            "title": "Paper A",
            "year": 2021,
            "url": "https://s2/a",
            "source": "semantic_scholar",
        }
    ]


def test_network_failure_returns_empty_and_is_traced(monkeypatch):
    def boom(*a, **k):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(literature.requests, "get", boom)
    t = trace.Trace()
    assert literature.search("arxiv", "query", trace=t) == []
    event = t.events()[0]
    assert event["kind"] == "tool"
    assert event["ok"] is False
    assert event["detail"] == "ConnectionError"


def test_http_error_returns_empty(monkeypatch):
    monkeypatch.setattr(
        literature.requests, "get", lambda *a, **k: FakeResponse(status=503)
    )
    assert literature.search("semantic_scholar", "query") == []


def test_empty_query_makes_no_request(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("no request expected")

    monkeypatch.setattr(literature.requests, "get", fail)
    assert literature.search("arxiv", "!!!") == []


def test_unknown_source_is_rejected():
    try:
        literature.search("google", "x")
    except ValueError:
        return
    raise AssertionError("expected ValueError")
