"""
Trace of model and tool calls made during one review.

Each event records the kind of call, its name, latency, success, and token
counts when the provider reports them. Tokens are None when the provider does
not report usage (for example Ollama through this client). Traces never record
prompt or response text, so writing one to disk does not copy the paper.
"""

import json
import threading
import time
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional


class Trace:
    def __init__(self) -> None:
        self._events: List[Dict[str, Any]] = []
        self._lock = threading.Lock()

    def record(
        self,
        kind: str,
        name: str,
        *,
        latency_ms: float,
        ok: bool,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        detail: Optional[str] = None,
    ) -> None:
        event: Dict[str, Any] = {
            "seq": 0,
            "kind": kind,
            "name": name,
            "latency_ms": round(latency_ms, 1),
            "ok": ok,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        }
        if detail:
            event["detail"] = detail[:200]
        with self._lock:
            event["seq"] = len(self._events) + 1
            self._events.append(event)

    @contextmanager
    def timed(self, kind: str, name: str) -> Iterator[Dict[str, Any]]:
        """Times a block. The caller sets 'ok', tokens and 'detail' on the yielded dict."""
        info: Dict[str, Any] = {"ok": False}
        start = time.monotonic()
        try:
            yield info
        finally:
            self.record(
                kind,
                name,
                latency_ms=(time.monotonic() - start) * 1000,
                ok=bool(info.get("ok")),
                prompt_tokens=info.get("prompt_tokens"),
                completion_tokens=info.get("completion_tokens"),
                detail=info.get("detail"),
            )

    def events(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(e) for e in self._events]

    def write_jsonl(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as handle:
            for event in self.events():
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
