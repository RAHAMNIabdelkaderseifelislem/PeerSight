"""Local web app (v1.1). Standard library only.

Run with `peersight web`. The server binds to 127.0.0.1 by default.

The app is one page (HTML, CSS, and JavaScript from `peersight/webui`) that
talks to a small JSON API:

    GET  /api/status                     versions, providers, limits
    GET  /api/reviews                    reviews started in this session
    POST /api/reviews                    start a review (returns 202 and an id)
    GET  /api/reviews/{id}               status, and the result when done
    PUT  /api/reviews/{id}/plan          save revision-plan statuses and responses
    GET  /api/reviews/{id}/letter        response-to-reviewers draft (Markdown)
    GET  /api/reviews/{id}/export        full result as JSON

Security: requests whose Host header is not a local name are refused (this
blocks DNS rebinding). Requests from another site are refused (this blocks
cross-site requests). Writes must be JSON, so an HTML form on another site
cannot send them. Review text is shown with textContent, never as HTML.

Reviews and their results live in memory for this session. Nothing is written
to disk by the web app, except the temporary copy of an uploaded paper that
is deleted when the review ends.
"""

import base64
import binascii
import json
import logging
import os
import re
import shutil
import tempfile
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from typing import Any, Dict, List, Optional, Tuple

from . import __version__, api, providers, revision

logger = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB for a paper
MAX_BODY_BYTES = 14 * 1024 * 1024  # base64 adds about a third
MAX_TEXT_CHARS = 200_000  # venue profiles and pasted text
MAX_COMMENT_CHARS = 5_000  # response text in the revision plan
MAX_JOBS = 50  # reviews kept in memory for this session
ALLOWED_SUFFIXES = (".txt", ".pdf", ".docx", ".tex", ".latex")
LOCAL_PROVIDERS = ("ollama",)  # providers that keep the paper on this computer
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")

REVIEW_FAILED = "Review failed. See the server log for details."
INPUT_FAILED = "Could not read the input. Check the file type and contents."

_ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/static/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/static/style.css": ("style.css", "text/css; charset=utf-8"),
}


def _asset(name: str) -> bytes:
    return resources.files("peersight.webui").joinpath(name).read_bytes()


class JobStore:
    """Thread-safe in-memory store for reviews started in this session."""

    def __init__(self) -> None:
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def add(self, job: Dict[str, Any]) -> None:
        with self._lock:
            self._jobs[job["id"]] = job
            if len(self._jobs) > MAX_JOBS:
                finished = [
                    j for j in self._jobs.values() if j["status"] in ("done", "failed")
                ]
                if finished:
                    oldest = min(finished, key=lambda j: j["created"])
                    del self._jobs[oldest["id"]]

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def update(self, job_id: str, **fields: Any) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(fields)

    def list(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [
                dict(j)
                for j in sorted(
                    self._jobs.values(), key=lambda j: j["created"], reverse=True
                )
            ]


def _job_view(job: Dict[str, Any]) -> Dict[str, Any]:
    """The part of a job that the browser may see."""
    now = time.time()
    end = job.get("finished") or now
    started = job.get("started") or job["created"]
    return {
        "id": job["id"],
        "title": job["title"],
        "provider": job["provider"],
        "status": job["status"],
        "created": job["created"],
        "elapsed": (
            round(end - started, 1)
            if job["status"] in ("running", "done", "failed")
            else 0
        ),
        "error": job.get("error"),
        "options": job["options"],
        "result": job.get("result"),
        "plan": job.get("plan"),
    }


def _run_job(
    store: JobStore,
    job_id: str,
    paper: bytes,
    suffix: str,
    venue: str,
    provider: str,
    options: Dict[str, Any],
) -> None:
    """Runs one review on a background thread and records the outcome."""
    workdir = tempfile.mkdtemp(prefix="peersight-web-")
    try:
        paper_path = os.path.join(workdir, "paper" + suffix)
        with open(paper_path, "wb") as handle:
            handle.write(paper)
        venue_path = None
        if venue:
            venue_path = os.path.join(workdir, "venue.txt")
            with open(venue_path, "w", encoding="utf-8") as handle:
                handle.write(venue)
        store.update(job_id, status="running", started=time.time())
        result = api.review(
            paper_path,
            provider=provider,
            venue_file=venue_path,
            reviewers=options["reviewers"],
            check_references=options["check_references"],
            check_citations=options["check_citations"],
            check_novelty=options["check_novelty"],
        )
        plan = revision.build_plan(result) if result.get("parsed") else None
        store.update(
            job_id, status="done", finished=time.time(), result=result, plan=plan
        )
    except api.ReviewError as e:
        logger.error(f"Web review failed: {e}")
        store.update(job_id, status="failed", finished=time.time(), error=REVIEW_FAILED)
    except (OSError, ValueError) as e:
        logger.error(f"Web review input error: {e}")
        store.update(job_id, status="failed", finished=time.time(), error=INPUT_FAILED)
    except Exception:  # keep the server alive; details go to the log only
        logger.exception("Unexpected error in web review")
        store.update(job_id, status="failed", finished=time.time(), error=REVIEW_FAILED)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def _parse_new_review(
    body: Dict[str, Any],
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Validates a new-review request. Returns (job-input, error-message)."""
    provider = body.get("provider", "ollama")
    if not isinstance(provider, str) or provider not in providers.PROVIDERS:
        return None, "Unknown provider."
    reviewers = body.get("reviewers", 1)
    if (
        isinstance(reviewers, bool)
        or not isinstance(reviewers, int)
        or not 1 <= reviewers <= 4
    ):
        return None, "Reviewers must be a whole number from 1 to 4."
    venue = body.get("venue", "") or ""
    if not isinstance(venue, str) or len(venue) > MAX_TEXT_CHARS:
        return None, "The venue profile is too long or not text."
    options = {
        "reviewers": reviewers,
        "check_references": bool(body.get("check_references", False)),
        "check_citations": bool(body.get("check_citations", False)),
        "check_novelty": bool(body.get("check_novelty", False)),
    }

    content_b64 = body.get("content_base64")
    text = body.get("text")
    filename = os.path.basename(str(body.get("filename") or "")).strip()
    if content_b64:
        if not isinstance(content_b64, str):
            return None, "The file could not be read."
        suffix = os.path.splitext(filename)[1].lower()
        if suffix not in ALLOWED_SUFFIXES:
            return None, "Choose a .txt, .pdf, .docx, or .tex file."
        try:
            paper = base64.b64decode(content_b64, validate=True)
        except (binascii.Error, ValueError):
            return None, "The file could not be read."
        if len(paper) > MAX_UPLOAD_BYTES:
            return None, "The file is larger than 10 MB."
        title = os.path.splitext(filename)[0] or "Uploaded paper"
    elif isinstance(text, str) and text.strip():
        paper = text.encode("utf-8")
        if len(paper) > MAX_UPLOAD_BYTES:
            return None, "The pasted text is larger than 10 MB."
        suffix = ".txt"
        title = "Pasted paper"
    else:
        return None, "Choose a file or paste the paper text first."

    return (
        {
            "paper": paper,
            "suffix": suffix,
            "title": title[:120],
            "filename": filename[:200],
            "venue": venue,
            "provider": provider,
            "options": options,
        },
        None,
    )


class PeerSightHandler(BaseHTTPRequestHandler):
    server_version = "PeerSightWeb"

    @property
    def store(self) -> JobStore:
        return self.server.store  # type: ignore[attr-defined]

    # ----- responses -------------------------------------------------------

    def _send(
        self,
        status: int,
        body: bytes,
        content_type: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'",
        )
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _error(self, status: int, message: str) -> None:
        self._json(status, {"error": message})

    # ----- checks ----------------------------------------------------------

    def _host_allowed(self) -> bool:
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        return host in ("127.0.0.1", "localhost", "::1")

    def _origin_allowed(self) -> bool:
        """Blocks cross-site requests. Requests without Origin (for example curl) are allowed."""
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
            and port == getattr(self.server, "server_port", None)
        )

    def _guard(self, write: bool) -> bool:
        if not self._host_allowed():
            self._send(403, b"Forbidden host.", "text/plain; charset=utf-8")
            return False
        if write and not self._origin_allowed():
            self._send(403, b"Forbidden origin.", "text/plain; charset=utf-8")
            return False
        return True

    def _read_json(self) -> Optional[Dict[str, Any]]:
        content_type = (
            (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        )
        if content_type != "application/json":
            self._error(415, "Send the request as JSON.")
            return None
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY_BYTES:
            self._error(413, "The request is too large.")
            return None
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._error(400, "The request is not valid JSON.")
            return None
        if not isinstance(body, dict):
            self._error(400, "The request must be a JSON object.")
            return None
        return body

    def _job_id_from(self, path: str, suffix: str = "") -> Optional[str]:
        prefix = "/api/reviews/"
        if not path.startswith(prefix) or not path.endswith(suffix):
            return None
        job_id = (
            path[len(prefix) : len(path) - len(suffix)]
            if suffix
            else path[len(prefix) :]
        )
        return job_id if JOB_ID_RE.match(job_id) else None

    # ----- routes ----------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802 (http.server naming)
        if not self._guard(write=False):
            return
        path = urllib.parse.urlsplit(self.path).path
        if path in _ASSETS:
            name, content_type = _ASSETS[path]
            self._send(200, _asset(name), content_type)
            return
        if path == "/api/status":
            self._json(
                200,
                {
                    "version": __version__,
                    "providers": sorted(providers.PROVIDERS),
                    "local_providers": list(LOCAL_PROVIDERS),
                    "default_provider": "ollama",
                    "max_upload_mb": MAX_UPLOAD_BYTES // (1024 * 1024),
                    "suffixes": list(ALLOWED_SUFFIXES),
                },
            )
            return
        if path == "/api/reviews":
            self._json(200, {"reviews": [_job_view(j) for j in self.store.list()]})
            return
        if path.endswith("/letter"):
            job = self._find_job(path, "/letter")
            if job is None:
                return
            if not job.get("plan"):
                self._error(
                    409,
                    "This review has no revision plan (it may have failed or the output was not parsed).",
                )
                return
            letter = revision.response_letter(job["plan"], paper_title=job["title"])
            self._send(200, letter.encode("utf-8"), "text/markdown; charset=utf-8")
            return
        if path.endswith("/export"):
            job = self._find_job(path, "/export")
            if job is None:
                return
            body = json.dumps(_job_view(job), ensure_ascii=False, indent=2).encode(
                "utf-8"
            )
            name = f"peersight-{job['id'][:8]}.json"
            self._send(
                200,
                body,
                "application/json; charset=utf-8",
                {"Content-Disposition": f'attachment; filename="{name}"'},
            )
            return
        job = self._find_job(path, "")
        if job is not None:
            self._json(200, _job_view(job))
            return
        self._error(404, "Not found.")

    def _find_job(self, path: str, suffix: str) -> Optional[Dict[str, Any]]:
        job_id = self._job_id_from(path, suffix)
        if job_id is None:
            self._error(404, "Not found.")
            return None
        job = self.store.get(job_id)
        if job is None:
            self._error(404, "No such review in this session.")
        return job

    def do_POST(self) -> None:  # noqa: N802
        if not self._guard(write=True):
            return
        path = urllib.parse.urlsplit(self.path).path
        if path != "/api/reviews":
            self._error(404, "Not found.")
            return
        body = self._read_json()
        if body is None:
            return
        job_input, error = _parse_new_review(body)
        if error or job_input is None:
            self._error(400, error or "Invalid request.")
            return
        job_id = uuid.uuid4().hex
        job = {
            "id": job_id,
            "title": job_input["title"],
            "filename": job_input["filename"],
            "provider": job_input["provider"],
            "options": job_input["options"],
            "status": "queued",
            "created": time.time(),
            "started": None,
            "finished": None,
            "error": None,
            "result": None,
            "plan": None,
        }
        self.store.add(job)
        worker = threading.Thread(
            target=_run_job,
            args=(
                self.store,
                job_id,
                job_input["paper"],
                job_input["suffix"],
                job_input["venue"],
                job_input["provider"],
                job_input["options"],
            ),
            daemon=True,
        )
        worker.start()
        self._json(202, {"id": job_id, "status": "queued"})

    def do_PUT(self) -> None:  # noqa: N802
        if not self._guard(write=True):
            return
        path = urllib.parse.urlsplit(self.path).path
        job_id = self._job_id_from(path, "/plan")
        if job_id is None:
            self._error(404, "Not found.")
            return
        job = self.store.get(job_id)
        if job is None:
            self._error(404, "No such review in this session.")
            return
        if not job.get("plan"):
            self._error(409, "This review has no revision plan to edit.")
            return
        body = self._read_json()
        if body is None:
            return
        items_in = body.get("items")
        if not isinstance(items_in, list):
            self._error(400, "Send the plan as an object with an 'items' list.")
            return
        plan = json.loads(json.dumps(job["plan"]))  # private copy
        by_id = {item.get("id"): item for item in plan["items"]}
        for change in items_in:
            if not isinstance(change, dict) or change.get("id") not in by_id:
                self._error(400, "A plan item id does not match this review.")
                return
            target = by_id[change["id"]]
            status = change.get("status", target.get("status", "open"))
            if status not in revision.STATUSES:
                self._error(400, f"Unknown status: {status}")
                return
            response = change.get("response", target.get("response", ""))
            if not isinstance(response, str) or len(response) > MAX_COMMENT_CHARS:
                self._error(400, "A response is too long or not text.")
                return
            target["status"] = status
            target["response"] = response
        try:
            revision.validate_plan(plan)
        except ValueError as e:
            self._error(400, str(e))
            return
        self.store.update(job_id, plan=plan)
        job = self.store.get(job_id)
        if job is None:
            self._error(404, "Review not found.")
            return
        self._json(200, _job_view(job))

    def log_message(self, format: str, *args) -> None:  # quiet by default
        logger.debug("web: " + format % args)


def make_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), PeerSightHandler)
    server.store = JobStore()  # type: ignore[attr-defined]
    return server


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in LOCAL_HOSTS:
        logger.warning(
            f"Binding to {host}, which is not a loopback address. Anyone who can reach it can send papers."
        )
    server = make_server(host, port)
    print(f"PeerSight web app on http://{host}:{server.server_port}/ (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
