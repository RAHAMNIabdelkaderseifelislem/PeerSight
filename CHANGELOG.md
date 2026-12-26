# Changelog

All notable changes to PeerSight are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
