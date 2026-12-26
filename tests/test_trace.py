"""Tests for the call trace (trace.py)."""

import json

import pytest

from peersight import trace


def test_record_assigns_sequence_numbers():
    t = trace.Trace()
    t.record(
        "model", "m1", latency_ms=12.34, ok=True, prompt_tokens=10, completion_tokens=5
    )
    t.record("tool", "search_paper", latency_ms=0.0, ok=True, detail="2 paragraphs")
    events = t.events()
    assert [e["seq"] for e in events] == [1, 2]
    assert events[0]["latency_ms"] == 12.3
    assert events[0]["prompt_tokens"] == 10
    assert events[1]["detail"] == "2 paragraphs"


def test_timed_records_failure_by_default():
    t = trace.Trace()
    with t.timed("model", "x"):
        pass
    assert t.events()[0]["ok"] is False


def test_timed_records_success_and_tokens():
    t = trace.Trace()
    with t.timed("model", "x") as info:
        info.update(ok=True, prompt_tokens=7, completion_tokens=3)
    event = t.events()[0]
    assert event["ok"] is True
    assert (event["prompt_tokens"], event["completion_tokens"]) == (7, 3)


def test_timed_records_exception_as_failure():
    t = trace.Trace()
    with pytest.raises(RuntimeError):
        with t.timed("model", "x"):
            raise RuntimeError("boom")
    assert t.events()[0]["ok"] is False


def test_events_returns_copies():
    t = trace.Trace()
    t.record("model", "m", latency_ms=1, ok=True)
    t.events()[0]["ok"] = False
    assert t.events()[0]["ok"] is True


def test_detail_is_truncated():
    t = trace.Trace()
    t.record("tool", "t", latency_ms=0, ok=True, detail="x" * 500)
    assert len(t.events()[0]["detail"]) == 200


def test_write_jsonl(tmp_path):
    t = trace.Trace()
    t.record("model", "m", latency_ms=1, ok=True)
    t.record("tool", "t", latency_ms=2, ok=False)
    out = tmp_path / "trace.jsonl"
    t.write_jsonl(str(out))
    lines = out.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["name"] for line in lines] == ["m", "t"]
