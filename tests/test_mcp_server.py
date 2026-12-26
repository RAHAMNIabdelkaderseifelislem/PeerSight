"""Tests for the MCP server wrapper. The tool function is tested without the mcp package."""

import pytest

from peersight import core, mcp_server


def test_literature_requires_agent_loop():
    result = mcp_server.review_paper_tool(
        "paper.txt", agent_loop=False, literature="arxiv"
    )
    assert result["ok"] is False
    assert "agent_loop" in result["error"]


def test_unknown_literature_source_is_rejected():
    result = mcp_server.review_paper_tool(
        "paper.txt", agent_loop=True, literature="google"
    )
    assert result["ok"] is False


def test_success_returns_review_and_disclosure(monkeypatch):
    seen = {}

    def fake(path, **kwargs):
        seen.update(kwargs)
        return True, {"summary": "s", "weaknesses": "w"}

    monkeypatch.setattr(core, "generate_review", fake)
    result = mcp_server.review_paper_tool(
        "paper.txt", agent_loop=True, literature="arxiv"
    )
    assert result["ok"] is True
    assert result["review"]["summary"] == "s"
    assert "arxiv" in result["disclosure"]
    assert seen["literature_source"] == "arxiv"
    assert seen["trace"] is True


def test_failure_is_reported(monkeypatch):
    monkeypatch.setattr(core, "generate_review", lambda path, **k: (False, None))
    result = mcp_server.review_paper_tool("paper.txt")
    assert result == {
        "ok": False,
        "error": "Review generation failed. See the server logs.",
        "disclosure": None,
    }


def test_build_server_registers_review_tool():
    pytest.importorskip("mcp.server.fastmcp")
    server = mcp_server.build_server()
    names = [t.name for t in server._tool_manager.list_tools()]
    assert "review_paper" in names
