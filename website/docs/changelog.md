---
sidebar_position: 9
---

# Changelog

The full changelog is kept in the repository as [CHANGELOG.md](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/blob/master/CHANGELOG.md).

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
