"""End-to-end checks of core.generate_review with the model calls replaced by fakes."""

import json

from peersight import core, providers, trace

PAPER = (
    "A Study of Graph Folding\n\n"
    "We propose a graph method. The experiments use a single small dataset.\n\n"
    "Limitations are not discussed in detail.\n\n"
    "References\n[1] Smith. Graph folding. 2020.\n"
)

REVIEW_MARKDOWN = (
    "## Summary\nThe paper proposes a graph method.\n\n"
    "## Strengths\nClear idea.\n\n"
    "## Weaknesses / Areas for Improvement\n"
    "1. The dataset is small.\n2. Limitations are missing.\n\n"
    "## Recommendation\nMajor Revision\n"
)


class FakeProvider:
    """Stands in for the network provider. Everything above it runs for real."""

    name = "fake"
    supports_json_schema = False
    last_usage = None

    def __init__(self, decide_replies):
        self.decide_replies = list(decide_replies)

    def generate(
        self,
        prompt,
        *,
        model,
        temperature=None,
        top_k=None,
        top_p=None,
        timeout=None,
        json_schema=None,
    ):
        if "determine the primary academic specialty" in prompt:
            return "Biology"
        if "You are checking one weakness" in prompt:
            if not self.decide_replies:
                return None
            return json.dumps(self.decide_replies.pop(0))
        if (
            "Section" in prompt
            and "notes" in prompt.lower()
            and "## Summary" not in prompt
        ):
            return "Factual notes."
        return REVIEW_MARKDOWN


def _patch_models(monkeypatch, decide_replies):
    fake = FakeProvider(decide_replies)
    monkeypatch.setattr(providers, "get_provider", lambda name=None, api_url=None: fake)
    monkeypatch.setattr(
        providers.config, "PEERSIGHT_MODEL", "fake-model", raising=False
    )


def _paper(tmp_path):
    path = tmp_path / "paper.txt"
    path.write_text(PAPER, encoding="utf-8")
    return str(path)


def test_structured_review_is_returned_with_output_format(monkeypatch, tmp_path):
    _patch_models(monkeypatch, [])
    ok, result = core.generate_review(_paper(tmp_path))
    assert ok is True
    assert isinstance(result, dict)
    assert (
        result["output_format"] == "text"
    )  # provider lacks schema support; text parser used
    assert result["recommendation"] == "Major Revision"
    assert result["summary"] == "The paper proposes a graph method."
    assert result["input"]["condensed"] is False


def test_agent_loop_keeps_drops_and_traces(monkeypatch, tmp_path):
    _patch_models(
        monkeypatch,
        [
            {"action": "search_paper", "query": "single small dataset"},
            {
                "action": "decide",
                "decision": "keep",
                "reason": "Confirmed.",
                "evidence_ids": ["¶1"],
            },
            {
                "action": "decide",
                "decision": "drop",
                "reason": "Limitations are discussed.",
            },
        ],
    )
    ok, result = core.generate_review(_paper(tmp_path), agent_loop=True, trace=True)
    assert ok is True
    loop = result["agent_loop"]
    assert [item["decision"] for item in loop["items"]] == ["keep", "drop"]
    assert result["weaknesses_original"].startswith("1. The dataset is small.")
    assert result["weaknesses"] == "1. The dataset is small."
    kinds = {event["kind"] for event in result["trace"]}
    assert {"model", "tool"} <= kinds
    assert all(
        "prompt" not in event and "response" not in event for event in result["trace"]
    )


def test_literature_without_agent_loop_is_refused(monkeypatch, tmp_path):
    _patch_models(monkeypatch, [])
    ok, result = core.generate_review(
        _paper(tmp_path), literature_source="arxiv", agent_loop=False
    )
    assert ok is False
    assert result is None


def test_trace_file_is_written(monkeypatch, tmp_path):
    _patch_models(monkeypatch, [])
    out = tmp_path / "trace.jsonl"
    ok, _ = core.generate_review(_paper(tmp_path), trace_out=str(out))
    assert ok is True
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines and all(json.loads(line)["latency_ms"] >= 0 for line in lines)


def test_trace_class_is_used_directly():
    t = trace.Trace()
    assert t.events() == []


class SchemaProvider(FakeProvider):
    """Supports schema output: the reply is JSON that matches REVIEW_SCHEMA."""

    supports_json_schema = True

    def generate(
        self,
        prompt,
        *,
        model,
        temperature=None,
        top_k=None,
        top_p=None,
        timeout=None,
        json_schema=None,
    ):
        if "determine the primary academic specialty" in prompt:
            return "Biology"
        if (
            "Section" in prompt
            and "notes" in prompt.lower()
            and "## Summary" not in prompt
        ):
            return "Factual notes."
        self.received_schema = json_schema
        return json.dumps(
            {
                "summary": "The paper proposes a graph method.",
                "strengths": "Clear idea.",
                "weaknesses": "1. The dataset is small.",
                "recommendation": "Minor Revision",
            }
        )


def test_schema_reply_is_used_as_structured(monkeypatch, tmp_path):
    fake = SchemaProvider([])
    monkeypatch.setattr(providers, "get_provider", lambda name=None, api_url=None: fake)
    monkeypatch.setattr(
        providers.config, "PEERSIGHT_MODEL", "fake-model", raising=False
    )
    ok, result = core.generate_review(_paper(tmp_path))
    assert ok is True
    assert result["output_format"] == "structured"
    assert result["recommendation"] == "Minor Revision"
    assert fake.received_schema is not None
