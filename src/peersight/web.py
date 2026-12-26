"""Minimal local web UI (v0.5). Standard library only.

Run with `peersight web`. The server binds to 127.0.0.1 by default. Requests
whose Host header is not a local name are refused, which blocks DNS-rebinding
attacks against the local server. The UI is a skeleton: paste a paper, get a review.
"""

import html
import logging
import os
import shutil
import tempfile
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List
from urllib.parse import parse_qs

from . import api

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB of form data
PROVIDERS = ("ollama", "openai", "anthropic")
LOCAL_HOSTS = ("127.0.0.1", "localhost", "[::1]")
_PAGE_STYLE = (
    "body{font-family:system-ui,sans-serif;max-width:820px;margin:2rem auto;padding:0 1rem}"
    "textarea{width:100%;font-family:monospace}"
    "pre{white-space:pre-wrap;background:#f6f6f6;padding:1rem}"
)


def _page(body: str) -> bytes:
    doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>PeerSight</title>"
        f"<style>{_PAGE_STYLE}</style></head><body>"
        "<h1>PeerSight</h1>"
        f"{body}</body></html>"
    )
    return doc.encode("utf-8")


FORM_HTML = """
<form method="post" action="/review">
  <p><label>Paper text<br><textarea name="paper" rows="18" required></textarea></label></p>
  <p><label>Venue profile (optional)<br><textarea name="venue" rows="5"></textarea></label></p>
  <p><label>Provider
    <select name="provider">
      <option value="ollama">ollama (local)</option>
      <option value="openai">openai (cloud: paper is sent to the provider)</option>
      <option value="anthropic">anthropic (cloud: paper is sent to the provider)</option>
    </select></label></p>
  <p><button type="submit">Review</button></p>
</form>
"""


def render_review(result: Dict) -> str:
    if not result.get("parsed"):
        return f"<h2>Review</h2><pre>{html.escape(result.get('text', ''))}</pre>"
    parts: List[str] = ["<h2>Review</h2>"]
    for key, title in [
        ("summary", "Summary"),
        ("strengths", "Strengths"),
        ("weaknesses", "Weaknesses / Areas for Improvement"),
        ("recommendation", "Recommendation"),
    ]:
        parts.append(
            f"<h3>{title}</h3><pre>{html.escape(str(result.get(key, '')))}</pre>"
        )
    return "".join(parts)


class PeerSightHandler(BaseHTTPRequestHandler):
    server_version = "PeerSightWeb"

    def _send(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _host_allowed(self) -> bool:
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        return host in ("127.0.0.1", "localhost", "::1")

    def do_GET(self) -> None:  # noqa: N802 (http.server naming)
        if not self._host_allowed():
            self._send(403, _page("<p>Forbidden host.</p>"))
            return
        if self.path != "/":
            self._send(404, _page("<p>Not found.</p>"))
            return
        self._send(200, _page(FORM_HTML))

    def _origin_allowed(self) -> bool:
        """Blocks cross-site form posts from other websites (CSRF).

        A browser sends Origin on POST, and modern browsers send Sec-Fetch-Site.
        Requests without either header (for example curl) are allowed.
        """
        if (self.headers.get("Sec-Fetch-Site") or "").lower() == "cross-site":
            return False
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        try:
            parts = urllib.parse.urlsplit(origin)
            port = parts.port
        except ValueError:
            return False
        return (
            parts.scheme == "http"
            and (parts.hostname or "") in ("127.0.0.1", "localhost", "::1")
            and port == self.server.server_port
        )

    def do_POST(self) -> None:  # noqa: N802
        if not self._host_allowed() or not self._origin_allowed():
            self._send(403, _page("<p>Forbidden host.</p>"))
            return
        if self.path != "/review":
            self._send(404, _page("<p>Not found.</p>"))
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY_BYTES:
            self._send(413, _page("<p>Request too large or malformed.</p>"))
            return
        form = parse_qs(self.rfile.read(length).decode("utf-8", errors="replace"))
        paper = (form.get("paper", [""])[0]).strip()
        venue = (form.get("venue", [""])[0]).strip()
        provider = form.get("provider", ["ollama"])[0]
        if not paper:
            self._send(400, _page("<p>Paste a paper first.</p>" + FORM_HTML))
            return
        if provider not in PROVIDERS:
            self._send(400, _page("<p>Unknown provider.</p>" + FORM_HTML))
            return
        self._send(200, _page(self._run_review(paper, venue, provider)))

    def _run_review(self, paper: str, venue: str, provider: str) -> str:
        workdir = tempfile.mkdtemp(prefix="peersight-web-")
        try:
            paper_path = os.path.join(workdir, "paper.txt")
            with open(paper_path, "w", encoding="utf-8") as handle:
                handle.write(paper)
            venue_path = None
            if venue:
                venue_path = os.path.join(workdir, "venue.txt")
                with open(venue_path, "w", encoding="utf-8") as handle:
                    handle.write(venue)
            result = api.review(paper_path, provider=provider, venue_file=venue_path)
            return render_review(result) + FORM_HTML
        except api.ReviewError as e:
            logger.error(f"Web review failed: {e}")
            return f"<p>Review failed. See the server log.</p>{FORM_HTML}"
        except (OSError, ValueError) as e:
            logger.error(f"Web review input error: {e}")
            return f"<p>Could not read the input.</p>{FORM_HTML}"
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    def log_message(self, format: str, *args) -> None:  # quiet by default
        logger.debug("web: " + format % args)


def make_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), PeerSightHandler)


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in LOCAL_HOSTS:
        logger.warning(
            f"Binding to {host}, which is not a loopback address. Anyone who can reach it can send papers."
        )
    server = make_server(host, port)
    print(f"PeerSight web UI on http://{host}:{server.server_port}/ (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
