# PeerSight Roadmap

This document tracks the planned evolution of PeerSight from `v0.1.2` through
`v1.0`. Each version has a dedicated branch, small conventional commits, a
version bump + changelog update, and is merged via a Pull Request before the
next version begins (strict PR merge gate).

> **History note.** v0.2 to v1.0 were pushed, and their pull requests opened and merged, on 26 December 2026. Commit dates before v1.0 were set manually and should not be read as a development timeline.

Commits for `v0.1.2`–`v0.9` were given dates set by hand, using `GIT_AUTHOR_DATE` /
`GIT_COMMITTER_DATE`, and each release is tagged with its final commit's
timestamp. Those dates do not show when the work was done, and the windows
below are planning windows only. From `v1.0` onward, commits carry their real
dates. This change does not alter any commit date or rewrite any history. See [`COMMIT_SCHEDULE.md`](./COMMIT_SCHEDULE.md) for
the exact timestamp mapping.

Blackout periods (no commits): January 2026, May 2026, and late September 2026
through early December 2026.

---

## Version windows

| Version | Theme | Window | Status |
| ------- | ----- | ------ | ------ |
| **v0.1.2** | CI/CD pipeline (lint, tests, build, release/deploy) | 2025-06-16 → 2025-06-29 (weekends) | Planned |
| **v0.2** | Bug fixes, license, changelog | 2025-07-05 → 2025-08-10 (weekends) | Planned |
| **v0.3** | Long papers (chunking/token budget) + multi-provider | 2025-08-16 → 2025-09-28 (weekends) | Planned |
| **v0.4** | Venue profiles, prompt builder, evidence links, injection defences, reference checks | 2025-10-04 → 2025-12-28 (weekends) | Planned |
| **v0.5** | Python API, better CLI, local web UI | 2026-02-07 → 2026-04-26 (weekends) | Planned |
| **v0.6** | Venue fit, format checks, DOCX/LaTeX, OCR, Arabic & French | 2026-06-02 → 2026-07-18 (summer weekends + occasional weekdays) | Done (v0.6.0) |
| **v0.7** | Multi-reviewer, verification pass, novelty & citation checks | 2026-07-20 → 2026-08-29 (summer weekends + occasional weekdays) | Done (v0.7.0) |
| **v0.8** | Revision plan, re-review, response letter, batch review | 2026-08-31 → 2026-09-20 (early-Sep weekends + occasional weekdays) | Done (v0.8.0) |
| **v0.9** | Evaluation, security audit, feature freeze | 2026-12-12 → 2026-12-20 (weekends) | Done (v0.9.0) |
| **v1.0** | Stable API, 80% coverage, guides, Docker | 2026-12-26 onward (real time) | Done (v1.0.0) |

---

## Detailed plans

### v0.1.2 — CI/CD pipeline
- GitHub Actions: lint (`ruff`), format check (`black --check`), `pytest`,
  package build (`python -m build`), and a release/deploy workflow.
- Pre-commit hooks already present (`.pre-commit-config.yaml`); wire them into CI.
- Add workflow that builds the Docusaurus docs site and deploys to Vercel
  (deferred: needs `VERCEL_TOKEN` as a repository secret; not included in v0.1.2).
- Prerequisite for green CI: point the 6 stale tests at the current API
  (`format_strict_review_prompt`, `read_paper_file`, `_read_text_file_content`)
  and run `black` on `prompts.py`.
- Release workflow builds artifacts only; it does not publish to PyPI
  (publishing requires explicit approval).
- **Addresses:** CI portion of *No LICENSE / CI / changelog* (#21); test drift (#4) partially.

### v0.2 — Bug fixes, license, changelog
- Fix the 6 failing tests (removed-function drift): restore/modernize
  `prompts.format_review_prompt` call sites and `utils.read_text_file`
  (now `read_paper_file`).
- Fix `-o review.md` crash (bare-filename `os.makedirs("")` failure).
- Fix `.env` resolution after `pip install` (search CWD / project root / env).
- Validate the recommendation field; harden the heading parser.
- Strip `<think>` blocks from review **and** specialty output.
- Make LLM timeout configurable; surface HTTP status on failures.
- Fix default model tag; guard config parsing against bad values (no import-time crash).
- Avoid truncating legitimate review text at false end-markers.
- Reduce noisy INFO logging.
- Add `LICENSE` and `CHANGELOG.md`; refresh README/`--help`.
- **Addresses:** most Critical and High issues + several Other issues.

### v0.3 — Long papers + multi-provider
- Token budget / chunking for long papers; set `num_ctx`.
- Provider abstraction: Ollama, OpenAI-compatible, cloud APIs.
- **Addresses:** *num_ctx never set*, *no chunking/token budget*, *fixed timeout*
  (provider-level), *scanned-PDF* groundwork.

### v0.4 — Venue profiles, prompt builder, injection defences, references
- Venue profiles (pasted text, open APIs, official pages).
- Prompt builder with evidence links.
- Prompt-injection defences for untrusted paper text.
- Real reference checks (validate extracted references).
- Stop references from absorbing appendices.
- **Addresses:** *no prompt-injection defence*, *reference check unused*,
  *references absorb appendices*.

### v0.5 — Python API, better CLI, local web UI
- Public Python API (`peersight.review(...)`), richer CLI, minimal local web UI.

### v0.6 — Venue fit, format checks, DOCX/LaTeX, OCR, Arabic & French
- Venue-fit scoring, format checks, DOCX/LaTeX input, OCR for scanned PDFs
  (reports scanned PDFs), Arabic & French language support.
- **Addresses:** *scanned PDFs not reported* (OCR/reporting).

### v0.7 — Multi-reviewer, verification, novelty & citation checks
- Multiple reviewer personas, a verification pass, novelty and citation checks.

### v0.8 — Revision plan, re-review, response letter, batch review
- Structured revision plan, re-review loop, response-letter generation,
  batch review of many papers.

### v0.9 — Evaluation, security audit, feature freeze
- Evaluation harness (with sources/years only — no invented results),
  security audit, feature freeze.

### v1.0 — Stable release
- Stable public API, 80% test coverage, user guides, Docker image, and the
  production docs site.

---

## Docs site
The Docusaurus site lives in `website/` (install, quickstart, providers, venues,
CLI, API, privacy, changelog). Decision: the public docs are released on Vercel
with **v1.0**. Until then, `website/` is kept up to date in the repo for each
version, but it is not promoted to a public URL.

A protected preview deployment of the v0.2 site exists on the Vercel project
`peersight-docs`. It is behind Deployment Protection and is not the release.
