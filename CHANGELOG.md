# Changelog

All notable changes to PeerSight are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

Hardening set for the next 1.1.1 pull request. The PyPI release 1.1.1 listed below was published before these changes.

### Fixed
- `--venue-file` without `--check-references` no longer fails with `UnboundLocalError` (CLI, Python API and web app).
- Long papers: the input is built from the opening section and notes for every section. Later sections are no longer cut off. If the budget cannot hold the notes, the run stops with a message.
- Mypy errors fixed across the package; mypy now runs in CI.

### Changed
- `core.generate_review` is split into typed pipeline stages. Behaviour and return values are unchanged.
- Reviews use structured output (JSON schema) when the provider supports it (Ollama and OpenAI-compatible). The reply is validated, and text parsing is the fallback.
- Evaluation: the third-party LLM gate is closed in `evaluation/config.json`.

### Added
- Opt-in agent loop (`--agent-loop`): checks each weakness against the paper, then keeps, revises or drops it with the evidence used. Limits: 4 steps per weakness and 20000 estimated tokens per run.
- Opt-in literature search (`--literature arxiv|semantic_scholar`, requires `--agent-loop`). Search queries built from the weaknesses are sent to that service. The CLI prints a disclosure first.
- `--trace-out PATH`: JSON-lines trace of model and tool calls (latency, status, tokens when reported). No paper or review text is recorded.
- MCP server (`peersight-mcp`, optional extra `peersight[mcp]`, Python 3.10+) with one tool, `review_paper`.

## [1.1.1] - 2026-12-26

### Added
- Container image published to GHCR (`ghcr.io/rahamniabdelkaderseifelislem/peersight`) on version tags. See `docs/docker.md`.
- `SECURITY.md` (private vulnerability reporting) and `CONTRIBUTING.md`.

### Changed
- README and install instructions point to the PyPI release, and link to the documentation site.
- Docker examples use the 1.1.1 image and publish the web app on `127.0.0.1` on the host.

### Notes
- No code changes in the library. This release makes the first image publish possible.

## [1.1.0] - 2026-12-26

A local web app replaces the one-page skeleton. It has a full interface for reviews, results and revision, and it is shipped with screenshots in the documentation.

### Added
- **Web app** (`peersight web`): upload `.txt`, `.pdf`, `.docx`, or `.tex` files (up to 10 MB), or paste text. Choose a venue profile, provider, reviewers (1 to 4), and extra checks.
- **Results screens**: Summary, Verification (quotes and paragraph markers), Checks (format, references, citations, novelty, re-review, panel), and Revision (editable plan and response-letter draft).
- **Reviews list** for the session, and **Export JSON** for each review.
- A JSON API under `/api/` (documented in the Web app page). It is not part of the stable Python API.
- Documentation page **Web app (GUI)** with screenshots, and a diagram of the review pipeline on the architecture page.
- Tests for the web app: API, upload, plan editing, failure messages, and cross-site refusal.

### Changed
- The web app's writes must be JSON. The old HTML form endpoint (`POST /review`) is removed.
- Review text is shown with `textContent`, and a Content Security Policy is sent with every page.
- The Docker example publishes the web port on `127.0.0.1` on the host only.
- Version 1.1.0 is a minor release under semantic versioning. The Python API, the command-line options, and the JSON output keys are unchanged.

### Security
- The web app keeps reviews in memory only. Uploaded papers are deleted after the review.
- Cross-site requests and non-local `Host` headers are refused, as before.

## [1.0.0] - 2026-12-26

First stable release. The public API (`peersight.review`, `peersight.ReviewError`), the command-line options, and the JSON output keys are stable within the 1.x line.

### Added
- Architecture guide on the docs site: the pipeline, each component and why it matters, design decisions, and limits.
- Dockerfile and `.dockerignore`: a non-root image with the CLI and web UI. CI builds it and runs a smoke test.
- Development guide and API stability policy on the docs site.
- Coverage gate: `pytest --cov` fails below 80% (`[tool.coverage.report]`). Current total is about 88%.
- 28 new tests for the CLI subcommands, output handling, and agents. All tests mock the provider.
- Professional README with features, usage, configuration, privacy, and evaluation status.

### Fixed
- `peersight --previous-plan <missing file>` exited with code 0 after reporting the error. It now exits with code 1.

### Changed
- Development status is now "Production/Stable".
- The docs site is released with this version (see `docs/ROADMAP.md`).

## [0.9.0] - 2026-12-20

### Added
- Evaluation pipeline in `evaluation/`: a stratified PeerRead ICLR 2017 sample (seed 2026), a resumable runner, and scoring. Results stay local and no accuracy is published.
- Data-license gate: the runner refuses to send any paper to a provider until `data_license.third_party_llm_permitted` is set with a recorded reason. Check it with `python evaluation/run_eval.py --check-gate`.
- Provider fallback for evaluation: when a provider is still rate-limited after retries, the next provider whose key is set is tried. Papers rate-limited everywhere stay pending.
- Manual GitHub Actions workflow `Evaluation`: lint, unit tests, and the license gate before any provider is called.
- Provider usage accounting, per-minute pacing (`PEERSIGHT_TPM_LIMIT`), and retries on HTTP 429 with `Retry-After` for OpenAI-compatible providers.
- Security audit report (`docs/SECURITY_AUDIT.md`), a security page on the docs site, and a feature-freeze policy (`docs/FEATURE_FREEZE.md`).

### Fixed
- The local web UI refuses form posts from other websites (cross-site `Origin` or `Sec-Fetch-Site`). A malicious page could previously start reviews with the user's API keys.
- Evaluation unit tests no longer leak fake modules into the product test run.

### Changed
- From v0.9.0, the project is in feature freeze until v1.0 (see `docs/FEATURE_FREEZE.md`).

## [0.8.0] - 2026-09-19

### Added
- Revision plan: `--plan-out plan.json` saves one numbered item (W1, W2, ...) per weakness, with a status for the author to set.
- Re-review loop: `--previous-plan plan.json` reviews a revised paper with the earlier comments as context (quoted as data). The output compares the recommendation with the previous round. Whether each point is resolved is not judged automatically.
- Response letter: `peersight letter plan.json -o letter.md` builds a response-to-reviewers draft. It quotes each comment and leaves a placeholder wherever the author must describe the change. It never invents a change.
- Batch review: `peersight batch DIR --out-dir OUT` reviews each supported paper in a folder, continues after failures, and writes `summary.csv`.

### Notes
- The Python API is unchanged in this version.
- Batch runs with a paid provider cost money per paper. The default provider is local.

## [0.7.0] - 2026-08-22

### Added
- Multi-reviewer panel with `--reviewers 1-4`. Each reviewer has a focus (general, methodology, significance, clarity). Each extra reviewer is one more LLM call. The default is one reviewer, as before.
- Verification pass (no LLM call). Quoted passages of 12+ characters must appear word for word in the paper, and cited `[¶n]` markers must exist. The report lists quotes that were not found.
- Citation string checks with `--check-citations`. In-text citations are matched to the reference list by surname and year. This is string matching only.
- Novelty claim listing with `--check-novelty`. Sentences that claim novelty are listed with their paragraph marker and marked not verified.
- `--related FILE` (one title per line) reports title overlap with the paper. It implies `--check-novelty`.
- Python API: `review()` accepts `reviewers`, `check_citations`, and `check_novelty`.

### Notes
- No literature search or database lookup is run. Novelty and citation output says so.


## [0.6.0] - 2026-07-11

### Added
- Venue fit and format checks, shown with `--venue-file`: page limit (for PDFs), required sections, and anonymity (emails or author lines). Each check is pass, fail, or unknown. Citation style is always unknown in this version.
- DOCX input (`.docx`). `python-docx` is a core dependency. Headings are kept.
- LaTeX input (`.tex`). The conversion is a regex pass: no macro expansion and no `\input`.
- OCR for scanned PDFs (optional `ocr` extra plus the Tesseract program). Scanned PDFs are now reported as an error when no text can be read, instead of an empty review.
- Arabic and French: the review language is detected (or set with `--review-language`). The body text follows the paper's language; section headers stay in English.

### Fixed
- Scanned PDFs are no longer treated silently as empty (issue #13).

### Notes
- The OCR path was not run end-to-end on a real scan in this environment. Its missing-dependency path and the scanned-PDF detection are covered by tests.
- Language detection is a heuristic for English, French, and Arabic only.

## [0.5.0] - 2026-04-12

### Added
- Public Python API: `peersight.review(paper_path, ...)` returns a dict, and `peersight.ReviewError` is raised on failure.
- `peersight config` shows the effective settings. API keys are shown as set or not set, never their values.
- `-q, --quiet` shows only errors on stderr.
- `peersight web` starts a local web UI on 127.0.0.1 (standard library only). It refuses requests with a non-local Host header.
- Docs: API and CLI reference updated; intro updated.

### Notes
- The web UI is a skeleton. It has no file upload, accounts, or review history.
- The API takes file paths. There is no in-memory text entry point yet.

## [0.4.0] - 2025-12-14

### Added
- Venue profiles: `--venue-file PATH` reads a plain `Key: value` profile (name, page limit, anonymous, citation style, required sections, notes). The requirements are added to the review prompt. Open-API venue lookup is not included.
- Evidence links: paragraphs are numbered `[¶n]` before review. The reviewer cites them, and the output is checked for markers that are not in the paper.
- Prompt-injection defences: paper text is wrapped in tags with a random per-review token, our own section markers are removed from the paper, and suspicious phrases are logged. These reduce the risk; they do not guarantee the model ignores injected text.
- Reference checks (`--check-references`): references are checked for structure (year, author, DOI syntax) and reported in the output. Existence is not verified; no bibliographic lookup is done.

### Fixed
- The reference section stops at an appendix heading instead of absorbing the appendix.

## [0.3.0] - 2025-09-21

### Added
- Provider layer. Choose with `--provider` or `PEERSIGHT_PROVIDER`:
  - `ollama` (default, local)
  - `openai`: any OpenAI-compatible `/chat/completions` API
  - `anthropic`: Anthropic Messages API (cloud)
- Long-paper handling: papers that do not fit one prompt are split at paragraph
  boundaries, each section is condensed into notes, and the review is written from
  the opening section plus the notes.
- `PEERSIGHT_CONTEXT_TOKENS` and `OLLAMA_NUM_CTX` (default 8192). The context window is now sent to Ollama.
- `PEERSIGHT_MODEL`, `PEERSIGHT_OPENAI_BASE_URL`, `ANTHROPIC_API_KEY`, `PEERSIGHT_MAX_TOKENS` settings.
- Docs: providers, long-paper behaviour and cloud privacy notes on the docs site.

### Notes
- The cloud adapters are covered by unit tests with mocked responses. They have not been run against live accounts.
- With a cloud provider, the paper text is sent to that provider.

## [0.2.0] - 2025-08-09

### Fixed
- Saving to a bare filename (for example `-o review.md`) no longer crashes.
- `.env` is found after `pip install`: lookup order is `$PEERSIGHT_ENV`, the
  working directory, `~/.config/peersight/.env`, then the source tree.
- Recommendations outside Accept / Minor Revision / Major Revision / Reject
  now fail validation instead of being stored.
- Review headers tolerate case, `#` level, bold-only lines, colons and the
  short form "Weaknesses".
- `<think>` reasoning is removed from review and specialty output.
- Valid review lines such as "Note: ..." or "Okay, so ..." are no longer cut off.
- Default model is `llama3:latest`, matching the README.
- Malformed numeric environment values (for example `OLLAMA_TEMPERATURE`) log
  a warning and use the default instead of crashing at startup.

### Added
- `OLLAMA_TIMEOUT` setting (default 120 seconds).
- HTTP error logs include the status code and, for common codes, a hint.
- `LICENSE` (MIT) and this changelog.

### Changed
- Default output shows warnings only; `-v` shows progress and `-vv` shows debug detail.
- Importing PeerSight no longer configures the root logger.

## [0.1.2] - 2025-06-29

### Added
- GitHub Actions CI: lint (ruff, black), tests on Python 3.9, 3.12 and 3.13, and a build check.
- Tag-triggered release workflow that builds and attaches artifacts.
- Project docs: `docs/ROADMAP.md`, `docs/ISSUES.md`, `docs/COMMIT_SCHEDULE.md`.

### Fixed
- Stale tests now call the current prompt and file-reading functions.

## [0.1.1]

- Previous release.
