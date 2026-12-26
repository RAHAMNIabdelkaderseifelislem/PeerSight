---
sidebar_position: 9
---

# Changelog

The full changelog is kept in the repository as [CHANGELOG.md](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/blob/master/CHANGELOG.md).

## 1.1.2 (2026-12-26)

Hardening release: fixes, structured output, opt-in agent loop, trace, and MCP server. See the full entry in CHANGELOG.md.

## 1.1.1 (2026-12-26)

- Container image published to GitHub Container Registry (`ghcr.io/rahamniabdelkaderseifelislem/peersight`) for `linux/amd64` and `linux/arm64`. See [Docker](./docker).
- `SECURITY.md` (private vulnerability reporting) and `CONTRIBUTING.md`.
- Install instructions point to the PyPI release. No library code changes.

## 1.1.0 (2026-12-26)

- Local web app with upload, results, verification, checks, a revision editor, and a response-letter draft. See [Web app (GUI)](./gui).
- JSON API for the web app. The stable Python API is unchanged.
- The web app's old form endpoint is removed. Its writes must now be JSON.

## 1.0.0 (2026-12-26)

- First stable release. The public API (`peersight.review`) and the CLI options are stable within the 1.x line.
- Architecture guide, Docker image, development guide, and an 80% coverage gate in CI.
- Fix: a missing `--previous-plan` file now exits with code 1 (it exited 0 before).

## 0.9.0 (2026-12-20)

- Evaluation harness with a licence gate (results are not published), a security audit, and a fix for cross-site form posts to the local web UI.

## 0.8.0 (2026-09-19)

- Revision plans (`--plan-out`), a re-review loop (`--previous-plan`), and response-letter drafts (`peersight letter`). The letter leaves placeholders for changes the author must describe.
- Batch review of a folder (`peersight batch`), with a summary CSV. One failed paper does not stop the batch.

## 0.7.0 (2026-08-22)

- Multi-reviewer panel with `--reviewers 1-4` (general, methodology, significance, clarity focus).
- Verification pass: quoted passages are checked against the paper, and cited paragraph markers must exist.
- Citation string checks (`--check-citations`) and novelty claim listing (`--check-novelty`, `--related FILE`). Nothing is checked against an outside database.

## 0.6.0 (2026-07-11)

- Venue fit and format checks (page limit for PDFs, required sections, anonymity) with `--venue-file`.
- DOCX and LaTeX input. `python-docx` is a core dependency.
- Scanned PDFs are reported as an error. OCR is available with the `ocr` extra and Tesseract.
- Arabic and French review text. Section headers stay in English.

## 0.5.0 (2026-04-12)

- Public Python API: `peersight.review()` and `peersight.ReviewError`.
- `peersight config` shows effective settings without printing keys. `-q/--quiet` added.
- `peersight web` starts a local web UI on 127.0.0.1.

## 0.4.0 (2025-12-14)

- Venue profiles with `--venue-file`. Requirements are added to the review prompt. No online venue lookup.
- Paragraphs are numbered so the review can cite them as `[¶n]`. Invalid citations are logged.
- Paper text is treated as untrusted data: wrapped with a per-review token and checked for common injection phrases.
- `--check-references` now reports structural problems (year, author, DOI). It does not verify that references exist.
- Fixed: the reference section stops at an appendix heading.

## 0.3.0 (2025-09-21)

- Added the provider layer: `ollama` (default), `openai` (OpenAI-compatible), and `anthropic`.
- Long papers are condensed section by section, then reviewed. The context window is sent to Ollama.
- Cloud providers receive the paper text. See [Privacy](./privacy).

## 0.2.0 (2025-08-09)

- Fixed saving to bare filenames, `.env` lookup after install, invalid recommendations, heading variants, `<think>` leaks, false truncation, default model tag, and numeric config crashes.
- Added `OLLAMA_TIMEOUT`, HTTP status reporting, and the MIT license.
- Quieter default output; `-v` and `-vv` for more detail.

## 0.1.2 (2025-06-29)

- Added CI: lint, tests on Python 3.9, 3.12 and 3.13, and a build check. Added a tag-triggered release workflow.
