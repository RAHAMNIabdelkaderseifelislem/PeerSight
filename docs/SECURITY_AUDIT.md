# Security audit (v0.9)

Date: 2026-12-26. Scope: the code in `src/peersight/` at the start of v0.9, the
local web UI, the evaluation pipeline (`evaluation/`), and the GitHub Actions
workflows (`.github/workflows/`). This is a review by the maintainer with
automated tools. It is not an independent penetration test.

## Tools and commands

| Tool | Command | Result |
| --- | --- | --- |
| bandit 1.x | `bandit -r src/peersight -s B101` | 2 findings, both false positives (see F2) |
| pip-audit | `pip-audit --disable-pip --no-deps -r <freeze of the sandbox env>` | 7 known vulnerabilities, none in PeerSight's own dependencies (see F3) |
| Manual review | `subprocess`, `eval`, `exec`, `pickle`, `yaml.load`, `os.system` | none used in `src/` |
| Manual review | key handling, logging, Host/Origin checks, file names, output escaping | see F1 and the list of checks below |
| Test suite | `pytest -q` | 191 passed after the fixes |

## Findings

| ID | Severity | Status | Finding | Fix and verification |
| --- | --- | --- | --- | --- |
| F1 | Medium | Fixed in v0.9.0 | The local web UI (`peersight web`) accepted a POST to `/review` from any website the user visited. The Host check alone does not stop this, because the browser sends `Host: 127.0.0.1`. A malicious page could start reviews that spend the user's API budget. | POST now also requires a same-origin `Origin` (or none, for non-browser clients) and refuses `Sec-Fetch-Site: cross-site`. Tests: `test_cross_site_origin_is_refused`, `test_cross_site_fetch_metadata_is_refused`, `test_same_origin_post_is_allowed`. |
| F2 | Info | Not a defect | bandit B113 (`requests` call without timeout) at `providers.py` lines 163 and 235. | Both calls pass `timeout=`; the argument sits on a continuation line that the scanner did not read. Left as is. |
| F3 | Info | Environment only | pip-audit reports 7 vulnerabilities in `orjson` 3.11.9 (PYSEC-2026-4403, -4405, -4406) and `pillow` 13.0.0 (CVE-2026-137940). | Neither is a PeerSight dependency. They come from other packages in the audit sandbox. The project's own dependencies (`requests`, `pypdf`, `python-docx`, `lxml`, `python-dotenv`) showed no known vulnerabilities. Limit: the audit did not check a clean install of the released wheel. |
| F4 | Low | Fixed in v0.9.0 | The evaluation unit tests replaced the `peersight` modules in `sys.modules` and did not restore them. Pytest collects them, so the fakes leaked into the product tests and caused 10 failures. | Each test now restores the saved modules in `tearDown`. The full run is green. |
| F5 | Low | Accepted | The Actions cache keeps raw model reviews of copyrighted papers between runs. | Raw reviews are never uploaded as artifacts. Only `metrics.json`, `REPORT.md`, and `usage.json` are uploaded. The cache is scoped to this repository. |
| F6 | Note (pipeline, not security) | Open | Four NVIDIA evaluation results (`iclr2017-372`, `376`, `399`, `430`) came back with no review text and no error. They are recorded as done, so the resumable runner will not retry them. | Kept as recorded, per the owner's instruction. To fix before the next run: detect empty output and retry it. |

## Checks with no issue found

- **API keys.** Provider keys come from environment variables only. A search of the repo, the docs, and the evaluation folder found no key strings. `config.json` holds no keys. GitHub Actions secrets are used only in the `evaluate` job, which starts only after the license gate and the checks pass.
- **Logging.** No code logs an `Authorization` or `x-api-key` header, and none logs a key.
- **Model output in HTML.** The web UI escapes review text with `html.escape` (covered by `test_review_is_rendered_and_escaped`).
- **Local binding.** `peersight web` binds to `127.0.0.1` by default. Requests with a non-local Host header get 403. The request body is capped at `MAX_BODY_BYTES`.
- **File names.** `peersight batch` builds its file list with `os.listdir` and skips subfolders. Output names come from those base names, so no path traversal is possible from folder contents.
- **Deserialisation.** No `pickle`, no `yaml.load`, no `eval`. JSON is parsed with `json.loads` only.
- **Prompt injection.** Covered by the v0.4 defences (untrusted-content wrapping and logging). Not re-tested in this audit.
- **Evaluation data.** Evaluation papers are not sent to any provider while the data license gate is closed (see `evaluation/README.md`). The gate is closed, and no permission is on record.

## Limits of this audit

- Dynamic testing of the web UI was limited to the automated tests. No external scan was run.
- Dependency checks were done against the sandbox environment, not a locked release.
- Keys were pasted into chat and shell commands during the v0.8–v0.9 work. They were never written to files, commits, or logs. Rotate them after the evaluation and after the releases are finished: the Groq, OpenRouter, NVIDIA, Cohere and Gemini keys, and the GitHub token.
