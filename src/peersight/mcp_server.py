"""
PeerSight as an MCP server (stdio transport), so MCP clients can call it.

Install with the optional extra:  pip install "peersight[mcp]"  (needs Python 3.10+)
Run:                              peersight-mcp

The server exposes one tool, review_paper. It uses the same settings as the CLI
(config file, environment variables and the local Ollama default). The agent loop
and literature search are off unless the client asks for them. Literature search
sends query text over the network, and the tool result says so.
"""

import json
from typing import Any, Dict, Optional

from . import core

SERVER_NAME = "peersight"
LITERATURE_SOURCES = ("arxiv", "semantic_scholar")


def review_paper_tool(
    paper_path: str,
    agent_loop: bool = False,
    literature: Optional[str] = None,
) -> Dict[str, Any]:
    """Runs a review and returns a JSON-safe dict (ok, review or error, disclosure)."""
    if literature is not None and literature not in LITERATURE_SOURCES:
        return {
            "ok": False,
            "error": f"literature must be one of {list(LITERATURE_SOURCES)}",
        }
    if literature is not None and not agent_loop:
        return {"ok": False, "error": "literature needs agent_loop=true"}
    disclosure = None
    if literature is not None:
        disclosure = f"Search queries built from this paper's weaknesses were sent to {literature}."
    ok, result = core.generate_review(
        paper_path,
        agent_loop=agent_loop,
        literature_source=literature,
        trace=True,
    )
    if not ok or result is None:
        return {
            "ok": False,
            "error": "Review generation failed. See the server logs.",
            "disclosure": disclosure,
        }
    payload: Dict[str, Any] = {"ok": True, "disclosure": disclosure}
    if isinstance(result, dict):
        payload["review"] = json.loads(json.dumps(result, default=str))
    else:
        payload["review"] = {"text": str(result)}
    return payload


def build_server() -> Any:
    """Creates the FastMCP server. Requires the 'mcp' package (v1.x API)."""
    from mcp.server.fastmcp import FastMCP  # imported lazily: optional dependency

    server = FastMCP(SERVER_NAME)

    @server.tool()
    def review_paper(
        paper_path: str,
        agent_loop: bool = False,
        literature: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Review an academic paper file (PDF, DOCX, TXT, MD, TEX, LATEX).

        agent_loop: check each weakness against the paper (bounded, off by default).
        literature: "arxiv" or "semantic_scholar" to also search related work. This
        sends query text over the network. Requires agent_loop.
        """
        return review_paper_tool(
            paper_path, agent_loop=agent_loop, literature=literature
        )

    return server


def main() -> None:
    build_server().run()


if __name__ == "__main__":
    main()
