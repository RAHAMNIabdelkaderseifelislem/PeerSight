"""
Bounded agent loop: for each weakness, search the paper and (optionally) the
literature, then keep, revise or drop the weakness, with the evidence used.

Limits are enforced per weakness (max_steps: model and tool calls) and for the
whole loop (max_tokens, estimated from character counts when the provider does
not report usage). A weakness that reaches a limit without a decision is kept
unchanged and marked as such.

The loop only runs when the caller turns it on. The literature tool sends
query text to a remote service; the caller must disclose this before running.
"""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from . import budget, evidence, literature

logger = logging.getLogger(__name__)

DECISIONS = ("keep", "revise", "drop")
ACTIONS = ("search_paper", "search_literature", "decide")

DECISION_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": list(ACTIONS)},
        "query": {"type": "string"},
        "decision": {"type": "string", "enum": list(DECISIONS)},
        "revised": {"type": "string"},
        "reason": {"type": "string"},
        "evidence_ids": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["action"],
    "additionalProperties": False,
}

_ITEM_RE = re.compile(r"^\s*(?:\d+[.)]|[-*])\s+(.*\S)\s*$")
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z-]{3,}")
EXCERPT_CHARS = 300


@dataclass
class LoopLimits:
    max_steps: int = 4  # model and tool calls per weakness
    max_tokens: int = 20000  # estimated tokens for the whole loop
    literature_source: Optional[str] = None  # None = no network search


@dataclass
class _State:
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    steps: int = 0


def split_weaknesses(text: str) -> List[str]:
    """Splits a weaknesses section into items: numbered or bulleted lines, else paragraphs."""
    items = []
    for line in (text or "").splitlines():
        match = _ITEM_RE.match(line)
        if match:
            items.append(match.group(1).strip())
    if items:
        return items
    return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]


def find_in_paper(
    numbered_paper: str, query: str, limit: int = 3
) -> List[Dict[str, Any]]:
    """Ranks paragraphs by how many query words they contain. Local only."""
    words = {w.lower() for w in _WORD_RE.findall(query or "")}
    if not words:
        return []
    scored = []
    for paragraph in evidence.split_paragraphs(numbered_paper):
        marker = re.match(r"\[¶(\d+)\]\s*", paragraph)
        body = paragraph[marker.end() :] if marker else paragraph
        hits = sum(1 for w in words if w in body.lower())
        if hits:
            scored.append((hits, marker.group(1) if marker else "?", body))
    scored.sort(key=lambda item: (-item[0], int(item[1]) if item[1].isdigit() else 0))
    return [
        {
            "type": "paper",
            "id": f"¶{number}",
            "excerpt": body[:EXCERPT_CHARS],
        }
        for _, number, body in scored[:limit]
    ]


def parse_decision(raw: Optional[str]) -> Optional[Dict[str, Any]]:
    """Returns a validated decision object from model output, or None."""
    if not raw:
        return None
    text = raw.strip()
    match = re.search(r"\{.*\}", text, re.S)
    if match is None:
        return None
    try:
        value = json.loads(match.group(0))
    except ValueError:
        return None
    if not isinstance(value, dict) or value.get("action") not in ACTIONS:
        return None
    if value["action"] == "decide":
        if value.get("decision") not in DECISIONS:
            return None
        if value["decision"] == "revise" and not str(value.get("revised", "")).strip():
            return None
    return value


def _prompt(weakness: str, state: _State, literature_on: bool) -> str:
    lines = [
        "You are checking one weakness from a peer review against the paper.",
        f"Weakness: {weakness}",
        "Evidence gathered so far:",
    ]
    if state.evidence:
        for item in state.evidence:
            if item["type"] == "paper":
                lines.append(f"- paper {item['id']}: {item['excerpt']}")
            else:
                lines.append(f"- literature: {item['title']} ({item.get('year')})")
    else:
        lines.append("- (none)")
    actions = ["search_paper"]
    if literature_on:
        actions.append("search_literature")
    actions.append("decide")
    lines.append(
        "Return one JSON object. action is one of: "
        + ", ".join(actions)
        + ". For search_paper or search_literature, set query to the search terms. "
        "For decide, set decision to keep, revise or drop, set revised to the corrected "
        "weakness text when revising, give reason, and list the paper ids or literature "
        "titles you relied on in evidence_ids. Do not invent paper ids."
    )
    return "\n".join(lines)


def run(
    weaknesses: List[str],
    *,
    numbered_paper: str,
    ask: Callable[[str], Optional[str]],
    limits: LoopLimits,
    trace: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Runs the loop over each weakness. ask(prompt) returns the model's raw reply.
    Returns the kept and revised weaknesses, and one record per weakness.
    """
    literature_on = limits.literature_source is not None
    records: List[Dict[str, Any]] = []
    tokens_used = 0
    for weakness in weaknesses:
        if tokens_used >= limits.max_tokens:
            records.append(
                {
                    "original": weakness,
                    "status": "not_checked",
                    "decision": "keep",
                    "text": weakness,
                    "evidence": [],
                    "steps": 0,
                }
            )
            continue
        state = _State()
        decided: Optional[Dict[str, Any]] = None
        while decided is None and state.steps < limits.max_steps:
            if tokens_used >= limits.max_tokens:
                break
            prompt = _prompt(weakness, state, literature_on)
            raw = ask(prompt)
            state.steps += 1
            tokens_used += budget.estimate_tokens(prompt) + budget.estimate_tokens(
                raw or ""
            )
            action = parse_decision(raw)
            if action is None:
                logger.warning(
                    "Agent loop: model reply was not a valid action; step used."
                )
                continue
            if action["action"] == "search_paper":
                found = find_in_paper(numbered_paper, str(action.get("query", "")))
                state.evidence.extend(found)
                if trace is not None:
                    trace.record(
                        "tool",
                        "search_paper",
                        latency_ms=0.0,
                        ok=True,
                        detail=f"{len(found)} paragraphs",
                    )
            elif action["action"] == "search_literature":
                if not literature_on:
                    continue
                found = literature.search(
                    limits.literature_source,  # type: ignore[arg-type]
                    str(action.get("query", "")),
                    trace=trace,
                )
                for item in found:
                    state.evidence.append({"type": "literature", **item})
            else:
                decided = action
        if decided is not None:
            decision = decided["decision"]
            text: Optional[str] = weakness
            if decision == "revise":
                text = str(decided["revised"]).strip()
            elif decision == "drop":
                text = None
            status = "decided"
        else:
            decision, text, status = "keep", weakness, "limit_reached"
            decided = {"reason": "No decision within the step or token limit."}
        records.append(
            {
                "original": weakness,
                "status": status,
                "decision": decision,
                "text": text,
                "reason": str(decided.get("reason", ""))[:500],
                "evidence": state.evidence,
                "cited": [str(x) for x in decided.get("evidence_ids", []) or []],
                "steps": state.steps,
            }
        )
    kept = [r["text"] for r in records if r["text"]]
    return {
        "weaknesses": "\n".join(f"{i}. {t}" for i, t in enumerate(kept, start=1)),
        "items": records,
        "estimated_tokens": tokens_used,
        "limits": {
            "max_steps_per_weakness": limits.max_steps,
            "max_tokens": limits.max_tokens,
            "literature_source": limits.literature_source,
        },
    }
