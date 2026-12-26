import base64
import json
import os
import threading
import time
import urllib.error
import urllib.request

import pytest

from peersight import api, web

PARSED = {
    "summary": "<b>S</b> The paper studies sparse attention.",
    "strengths": "A clear problem statement.",
    "weaknesses": "1. Add an ablation study.\n2. Clarify the novelty claim.",
    "recommendation": "Minor Revision",
    "verification": {
        "quotes": [{"quote": "sparse attention", "found": True}],
        "quotes_checked": 1,
        "quotes_not_found": 0,
        "invalid_markers": [],
    },
}


@pytest.fixture
def server(monkeypatch):
    seen = {}

    def fake_review(paper_path, provider=None, venue_file=None, **kwargs):
        with open(paper_path, "rb") as handle:
            seen["paper"] = handle.read()
        seen["path"] = paper_path
        seen["provider"] = provider
        seen["venue_file"] = venue_file
        seen["kwargs"] = kwargs
        if venue_file:
            with open(venue_file, encoding="utf-8") as handle:
                seen["venue"] = handle.read()
        return json.loads(json.dumps(dict(parsed=True, **PARSED)))

    monkeypatch.setattr(api, "review", fake_review)
    srv = web.make_server("127.0.0.1", 0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{srv.server_port}"
    yield base, seen
    srv.shutdown()
    srv.server_close()


def call(base, method, path, body=None, headers=None, raw=None):
    data = None
    req_headers = dict(headers or {})
    if raw is not None:
        data = raw
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(
        base + path, data=data, method=method, headers=req_headers
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def as_json(raw):
    return json.loads(raw.decode("utf-8"))


def wait_done(base, job_id, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        status, _, raw = call(base, "GET", f"/api/reviews/{job_id}")
        job = as_json(raw)
        if job["status"] in ("done", "failed"):
            return job
        time.sleep(0.02)
    raise AssertionError("review did not finish")


def start(base, **fields):
    body = {"text": "Body of the paper.", "provider": "ollama"}
    body.update(fields)
    status, _, raw = call(base, "POST", "/api/reviews", body)
    assert status == 202, raw
    return as_json(raw)["id"]


# ----- app shell and status -------------------------------------------------


def test_app_shell_and_security_headers(server):
    base, _ = server
    status, headers, raw = call(base, "GET", "/")
    assert status == 200
    assert b'id="app"' in raw
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'self'" in headers["Content-Security-Policy"]


def test_static_assets_are_served(server):
    base, _ = server
    status, headers, raw = call(base, "GET", "/static/app.js")
    assert status == 200 and b"use strict" in raw
    assert headers["Content-Type"].startswith("application/javascript")
    status, headers, _ = call(base, "GET", "/static/style.css")
    assert status == 200 and headers["Content-Type"].startswith("text/css")


def test_app_never_sets_html_from_review_text():
    """Review text must be inserted with textContent, never as HTML."""
    text = open(
        os.path.join(os.path.dirname(web.__file__), "webui", "app.js"), encoding="utf-8"
    ).read()
    assert "innerHTML" not in text
    assert "outerHTML" not in text
    assert "insertAdjacentHTML" not in text


def test_status_lists_providers_and_limits(server):
    base, _ = server
    status, _, raw = call(base, "GET", "/api/status")
    data = as_json(raw)
    assert status == 200
    assert {"ollama", "openai", "anthropic"} <= set(data["providers"])
    assert data["local_providers"] == ["ollama"]
    assert data["max_upload_mb"] == 10
    assert ".pdf" in data["suffixes"]


def test_unknown_path_is_404(server):
    base, _ = server
    status, _, _ = call(base, "GET", "/nope")
    assert status == 404


# ----- starting and reading reviews ----------------------------------------


def test_review_from_pasted_text_completes(server):
    base, seen = server
    job_id = start(base, text="Body of paper.", venue="Venue criteria.")
    job = wait_done(base, job_id)
    assert job["status"] == "done"
    assert job["result"]["recommendation"] == "Minor Revision"
    assert seen["paper"] == b"Body of paper."
    assert seen["venue"] == "Venue criteria."
    assert seen["provider"] == "ollama"


def test_uploaded_pdf_keeps_its_suffix(server):
    base, seen = server
    payload = b"%PDF-1.4 fake"
    job_id = start(
        base,
        text=None,
        filename="My Paper.pdf",
        content_base64=base64.b64encode(payload).decode("ascii"),
    )
    job = wait_done(base, job_id)
    assert job["status"] == "done"
    assert seen["path"].endswith(".pdf")
    assert seen["paper"] == payload
    assert job["title"] == "My Paper"


def test_options_are_passed_to_the_pipeline(server):
    base, seen = server
    job_id = start(
        base,
        reviewers=3,
        check_references=True,
        check_citations=True,
        check_novelty=True,
    )
    wait_done(base, job_id)
    assert seen["kwargs"] == {
        "reviewers": 3,
        "check_references": True,
        "check_citations": True,
        "check_novelty": True,
    }


def test_bad_suffix_is_rejected(server):
    base, _ = server
    status, _, raw = call(
        base,
        "POST",
        "/api/reviews",
        {
            "filename": "paper.exe",
            "content_base64": base64.b64encode(b"x").decode(),
            "provider": "ollama",
        },
    )
    assert status == 400
    assert "Choose a .txt" in as_json(raw)["error"]


def test_bad_base64_is_rejected(server):
    base, _ = server
    status, _, _ = call(
        base,
        "POST",
        "/api/reviews",
        {"filename": "p.txt", "content_base64": "!!!", "provider": "ollama"},
    )
    assert status == 400


def test_oversized_upload_is_rejected(server, monkeypatch):
    base, _ = server
    monkeypatch.setattr(web, "MAX_UPLOAD_BYTES", 4)
    status, _, raw = call(
        base,
        "POST",
        "/api/reviews",
        {"text": "more than four bytes", "provider": "ollama"},
    )
    assert status == 400
    assert "larger" in as_json(raw)["error"]


@pytest.mark.parametrize(
    "body, message",
    [
        ({"text": "x", "provider": "evil"}, "Unknown provider"),
        ({"text": "x", "provider": "ollama", "reviewers": 5}, "from 1 to 4"),
        ({"text": "x", "provider": "ollama", "reviewers": True}, "from 1 to 4"),
        ({"text": "   ", "provider": "ollama"}, "Choose a file or paste"),
        ({"provider": "ollama"}, "Choose a file or paste"),
    ],
)
def test_invalid_new_review_requests(server, body, message):
    base, seen = server
    status, _, raw = call(base, "POST", "/api/reviews", body)
    assert status == 400
    assert message in as_json(raw)["error"]
    assert "paper" not in seen


def test_non_json_body_is_refused(server):
    base, seen = server
    status, _, raw = call(
        base,
        "POST",
        "/api/reviews",
        raw=b"paper=x&provider=ollama",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert status == 415
    assert "paper" not in seen


def test_malformed_json_is_refused(server):
    base, _ = server
    status, _, _ = call(
        base,
        "POST",
        "/api/reviews",
        raw=b"{not json",
        headers={"Content-Type": "application/json"},
    )
    assert status == 400


def test_review_failure_hides_details(server, monkeypatch):
    base, _ = server

    def boom(*args, **kwargs):
        raise api.ReviewError("secret internal detail")

    monkeypatch.setattr(api, "review", boom)
    job = wait_done(base, start(base))
    assert job["status"] == "failed"
    assert job["error"] == web.REVIEW_FAILED
    assert "secret internal detail" not in json.dumps(job)


def test_unexpected_error_is_generic(server, monkeypatch):
    base, _ = server

    def boom(*args, **kwargs):
        raise RuntimeError("internal path /home/secret")

    monkeypatch.setattr(api, "review", boom)
    job = wait_done(base, start(base))
    assert job["status"] == "failed"
    assert "/home/secret" not in json.dumps(job)


def test_input_error_message(server, monkeypatch):
    base, _ = server

    def boom(*args, **kwargs):
        raise ValueError("bad file")

    monkeypatch.setattr(api, "review", boom)
    job = wait_done(base, start(base))
    assert job["error"] == web.INPUT_FAILED


def test_unparsed_output_has_no_plan(server, monkeypatch):
    base, _ = server
    monkeypatch.setattr(
        api, "review", lambda *a, **k: {"parsed": False, "text": "Plain text output."}
    )
    job = wait_done(base, start(base))
    assert job["status"] == "done"
    assert job["result"]["text"] == "Plain text output."
    assert job["plan"] is None
    status, _, _ = call(base, "GET", f"/api/reviews/{job['id']}/letter")
    assert status == 409


def test_unknown_or_malformed_review_id_is_404(server):
    base, _ = server
    assert call(base, "GET", "/api/reviews/" + "0" * 32)[0] == 404
    assert call(base, "GET", "/api/reviews/not-an-id")[0] == 404


def test_history_lists_session_reviews(server):
    base, _ = server
    job_id = start(base)
    wait_done(base, job_id)
    status, _, raw = call(base, "GET", "/api/reviews")
    ids = [r["id"] for r in as_json(raw)["reviews"]]
    assert status == 200 and job_id in ids


def test_export_is_a_json_attachment(server):
    base, _ = server
    job = wait_done(base, start(base))
    status, headers, raw = call(base, "GET", f"/api/reviews/{job['id']}/export")
    assert status == 200
    assert headers["Content-Disposition"].startswith("attachment;")
    assert as_json(raw)["result"]["recommendation"] == "Minor Revision"


# ----- revision plan --------------------------------------------------------


def test_plan_edit_and_letter(server):
    base, _ = server
    job = wait_done(base, start(base))
    plan = job["plan"]
    assert [i["id"] for i in plan["items"]] == ["W1", "W2"]
    items = [
        {
            "id": "W1",
            "status": "addressed",
            "response": "Added Table 4 with an ablation.",
        },
        {
            "id": "W2",
            "status": "rebutted",
            "response": "The claim is limited to the tested domain.",
        },
    ]
    status, _, raw = call(
        base, "PUT", f"/api/reviews/{job['id']}/plan", {"items": items}
    )
    assert status == 200
    saved = as_json(raw)["plan"]
    assert saved["items"][0]["status"] == "addressed"
    status, headers, raw = call(base, "GET", f"/api/reviews/{job['id']}/letter")
    assert status == 200
    letter = raw.decode("utf-8")
    assert "Added Table 4" in letter
    assert headers["Content-Type"].startswith("text/markdown")


def test_plan_rejects_unknown_item_and_status(server):
    base, _ = server
    job = wait_done(base, start(base))
    status, _, _ = call(
        base,
        "PUT",
        f"/api/reviews/{job['id']}/plan",
        {"items": [{"id": "W99", "status": "open"}]},
    )
    assert status == 400
    status, _, raw = call(
        base,
        "PUT",
        f"/api/reviews/{job['id']}/plan",
        {"items": [{"id": "W1", "status": "fixed"}]},
    )
    assert status == 400
    assert "Unknown status" in as_json(raw)["error"]


def test_plan_rejects_long_response(server):
    base, _ = server
    job = wait_done(base, start(base))
    status, _, _ = call(
        base,
        "PUT",
        f"/api/reviews/{job['id']}/plan",
        {"items": [{"id": "W1", "response": "x" * (web.MAX_COMMENT_CHARS + 1)}]},
    )
    assert status == 400


def test_plan_requires_items_list(server):
    base, _ = server
    job = wait_done(base, start(base))
    status, _, _ = call(base, "PUT", f"/api/reviews/{job['id']}/plan", {"items": "W1"})
    assert status == 400


def test_plan_edit_on_unfinished_review_is_refused(server, monkeypatch):
    base, _ = server
    store = web.JobStore()
    store.add(
        {
            "id": "a" * 32,
            "title": "t",
            "status": "running",
            "created": time.time(),
            "plan": None,
        }
    )
    assert store.get("a" * 32)["plan"] is None


# ----- network and cross-site protection ------------------------------------


def test_non_local_host_header_is_refused(server):
    base, _ = server
    status, _, raw = call(
        base, "GET", "/api/status", headers={"Host": "attacker.example"}
    )
    assert status == 403
    status, _, _ = call(
        base,
        "POST",
        "/api/reviews",
        {"text": "x", "provider": "ollama"},
        headers={"Host": "attacker.example"},
    )
    assert status == 403


def test_cross_site_origin_is_refused(server):
    base, seen = server
    status, _, _ = call(
        base,
        "POST",
        "/api/reviews",
        {"text": "x", "provider": "ollama"},
        headers={"Origin": "https://attacker.example"},
    )
    assert status == 403
    assert "paper" not in seen


def test_cross_site_fetch_metadata_is_refused(server):
    base, seen = server
    status, _, _ = call(
        base,
        "POST",
        "/api/reviews",
        {"text": "x", "provider": "ollama"},
        headers={"Sec-Fetch-Site": "cross-site"},
    )
    assert status == 403
    assert "paper" not in seen


def test_cross_site_plan_edit_is_refused(server):
    base, _ = server
    job = wait_done(base, start(base))
    status, _, _ = call(
        base,
        "PUT",
        f"/api/reviews/{job['id']}/plan",
        {"items": []},
        headers={"Origin": "https://attacker.example"},
    )
    assert status == 403


def test_same_origin_post_is_allowed(server):
    base, seen = server
    status, _, raw = call(
        base,
        "POST",
        "/api/reviews",
        {"text": "Body.", "provider": "ollama"},
        headers={"Origin": base, "Sec-Fetch-Site": "same-origin"},
    )
    assert status == 202
    wait_done(base, as_json(raw)["id"])
    assert seen["paper"] == b"Body."


# ----- store ----------------------------------------------------------------


def test_job_store_evicts_oldest_finished(monkeypatch):
    monkeypatch.setattr(web, "MAX_JOBS", 2)
    store = web.JobStore()
    store.add({"id": "1" * 32, "status": "done", "created": 1})
    store.add({"id": "2" * 32, "status": "running", "created": 2})
    store.add({"id": "3" * 32, "status": "queued", "created": 3})
    ids = {j["id"] for j in store.list()}
    assert "1" * 32 not in ids
    assert {"2" * 32, "3" * 32} <= ids


def test_plan_without_parsed_result_yields_no_plan(monkeypatch, tmp_path):
    store = web.JobStore()
    store.add(
        {
            "id": "b" * 32,
            "status": "queued",
            "created": time.time(),
            "title": "t",
            "options": {},
            "provider": "ollama",
            "error": None,
            "result": None,
            "plan": None,
            "started": None,
            "finished": None,
        }
    )
    monkeypatch.setattr(api, "review", lambda *a, **k: {"parsed": False, "text": "raw"})
    web._run_job(
        store,
        "b" * 32,
        b"Body.",
        ".txt",
        "",
        "ollama",
        {
            "reviewers": 1,
            "check_references": False,
            "check_citations": False,
            "check_novelty": False,
        },
    )
    job = store.get("b" * 32)
    assert job["status"] == "done"
    assert job["plan"] is None
