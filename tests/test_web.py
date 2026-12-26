import threading
import urllib.error
import urllib.parse
import urllib.request

import pytest

from peersight import api, web


@pytest.fixture
def server(monkeypatch):
    seen = {}

    def fake_review(paper_path, provider=None, venue_file=None, **kwargs):
        with open(paper_path, encoding="utf-8") as handle:
            seen["paper"] = handle.read()
        seen["provider"] = provider
        seen["venue_file"] = venue_file
        return {
            "parsed": True,
            "summary": "<b>S</b>",
            "strengths": "A",
            "weaknesses": "B",
            "recommendation": "Accept",
        }

    monkeypatch.setattr(api, "review", fake_review)
    srv = web.make_server("127.0.0.1", 0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{srv.server_port}"
    yield base, seen
    srv.shutdown()
    srv.server_close()


def _post(base, data, host=None):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(base + "/review", data=body, method="POST")
    if host:
        req.add_header("Host", host)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def test_form_is_served(server):
    base, _ = server
    with urllib.request.urlopen(base + "/") as r:
        page = r.read().decode()
    assert '<textarea name="paper"' in page
    assert r.headers["X-Content-Type-Options"] == "nosniff"


def test_review_is_rendered_and_escaped(server):
    base, seen = server
    status, page = _post(base, {"paper": "Body of paper.", "provider": "ollama"})
    assert status == 200
    assert "Accept" in page
    assert "&lt;b&gt;S&lt;/b&gt;" in page  # model output is escaped
    assert seen["paper"] == "Body of paper."
    assert seen["provider"] == "ollama"


def test_empty_paper_is_rejected(server):
    base, _ = server
    status, page = _post(base, {"paper": "  ", "provider": "ollama"})
    assert status == 400
    assert "Paste a paper first" in page


def test_unknown_provider_is_rejected(server):
    base, _ = server
    status, _ = _post(base, {"paper": "x", "provider": "evil"})
    assert status == 400


def test_non_local_host_header_is_refused(server):
    base, _ = server
    status, page = _post(
        base, {"paper": "x", "provider": "ollama"}, host="attacker.example"
    )
    assert status == 403
    assert "Forbidden" in page


def _post_with_headers(base, data, headers):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(base + "/review", data=body, method="POST")
    for name, value in headers.items():
        req.add_header(name, value)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def test_cross_site_origin_is_refused(server):
    """A page on another site must not be able to start a review in the user's browser."""
    base, seen = server
    status, page = _post_with_headers(
        base,
        {"paper": "x", "provider": "ollama"},
        {"Origin": "https://attacker.example"},
    )
    assert status == 403
    assert "paper" not in seen


def test_cross_site_fetch_metadata_is_refused(server):
    base, seen = server
    status, _ = _post_with_headers(
        base,
        {"paper": "x", "provider": "ollama"},
        {"Sec-Fetch-Site": "cross-site"},
    )
    assert status == 403
    assert "paper" not in seen


def test_same_origin_post_is_allowed(server):
    base, seen = server
    origin = base  # http://127.0.0.1:<port>
    status, _ = _post_with_headers(
        base,
        {"paper": "Body.", "provider": "ollama"},
        {"Origin": origin, "Sec-Fetch-Site": "same-origin"},
    )
    assert status == 200
    assert seen["paper"] == "Body."


def test_unknown_path_is_404(server):
    base, _ = server
    with pytest.raises(urllib.error.HTTPError) as info:
        urllib.request.urlopen(base + "/nope")
    assert info.value.code == 404


def test_review_failure_shows_message_without_traceback(server, monkeypatch):
    base, _ = server

    def boom(*args, **kwargs):
        raise api.ReviewError("secret internal detail")

    monkeypatch.setattr(api, "review", boom)
    status, page = _post(base, {"paper": "x", "provider": "ollama"})
    assert status == 200
    assert "Review failed" in page
    assert "secret internal detail" not in page
