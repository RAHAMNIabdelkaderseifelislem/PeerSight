"""
Opt-in literature search for the agent loop (arXiv or Semantic Scholar).

Calling these functions sends the query text over the network to the chosen
service. The query is built from the paper's weaknesses, so it contains part
of the paper. The CLI says this before a run starts, and the docs describe it.
Nothing is sent unless the user asks for a literature source.
"""

import logging
import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

import requests

from . import trace as trace_mod

logger = logging.getLogger(__name__)

SOURCES = ("arxiv", "semantic_scholar")
MAX_QUERY_CHARS = 200
DEFAULT_LIMIT = 3
TIMEOUT_SECONDS = 15
_ATOM = "{http://www.w3.org/2005/Atom}"


def clean_query(query: str) -> str:
    """Removes characters that break the search syntax and limits the length."""
    text = re.sub(r"[^\w\s-]", " ", query or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:MAX_QUERY_CHARS]


def _arxiv(query: str, limit: int) -> List[Dict[str, Any]]:
    params: Dict[str, Any] = {"search_query": f"all:{query}", "max_results": limit}
    response = requests.get(
        "https://export.arxiv.org/api/query",
        params=params,
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    root = ET.fromstring(response.text)
    results: List[Dict[str, Any]] = []
    for entry in root.findall(f"{_ATOM}entry"):
        title = " ".join((entry.findtext(f"{_ATOM}title") or "").split())
        published = entry.findtext(f"{_ATOM}published") or ""
        results.append(
            {
                "title": title,
                "year": published[:4] or None,
                "url": (entry.findtext(f"{_ATOM}id") or "").strip(),
                "source": "arxiv",
            }
        )
    return results


def _semantic_scholar(query: str, limit: int) -> List[Dict[str, Any]]:
    params: Dict[str, Any] = {
        "query": query,
        "limit": limit,
        "fields": "title,year,url",
    }
    response = requests.get(
        "https://api.semanticscholar.org/graph/v1/paper/search",
        params=params,
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    data = response.json()
    results: List[Dict[str, Any]] = []
    for item in data.get("data", []) if isinstance(data, dict) else []:
        results.append(
            {
                "title": str(item.get("title") or ""),
                "year": item.get("year"),
                "url": str(item.get("url") or ""),
                "source": "semantic_scholar",
            }
        )
    return results


def search(
    source: str,
    query: str,
    *,
    limit: int = DEFAULT_LIMIT,
    trace: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    """
    Searches one literature source. Returns [] on any failure, and logs why.
    Every call is recorded in trace when one is given.
    """
    if source not in SOURCES:
        raise ValueError(f"Unknown literature source '{source}'. Choose: {SOURCES}.")
    cleaned = clean_query(query)
    if not cleaned:
        return []
    fetch = _arxiv if source == "arxiv" else _semantic_scholar
    context = trace if trace is not None else trace_mod.Trace()
    with context.timed("tool", f"literature:{source}") as info:
        try:
            results = fetch(cleaned, limit)
            info["ok"] = True
            info["detail"] = f"{len(results)} results"
            return results
        except (requests.RequestException, ET.ParseError, ValueError) as e:
            logger.warning(f"Literature search ({source}) failed: {e}")
            info["detail"] = type(e).__name__
            return []
