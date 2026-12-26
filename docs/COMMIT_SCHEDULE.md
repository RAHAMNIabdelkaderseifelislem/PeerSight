# Commit Schedule (manually dated history)

> **History note.** v0.2 to v1.0 were pushed, and their pull requests opened and merged, on 26 December 2026. Commit dates before v1.0 were set manually and should not be read as a development timeline.

This file is the commit-to-timestamp mapping for PeerSight releases before v1.0. It records the dates that were set on those commits. It does not describe a development timeline.

Timezone: Africa/Algiers (UTC+1). Each release is tagged on its final commit, using that commit's committer timestamp.

Blackout periods (no commits): January 2026, May 2026, late September 2026 through early December 2026.
Versions from v1.0 onward use real time and are never backdated.

## Actual commits (v0.1.2 to v0.6.0)

| Version | Commit | Author date = committer date | Subject |
|---|---|---|---|
| v0.1.2 | `02630a0` | 2025-06-21T14:20:57+01:00 | docs: add roadmap, issue tracker and commit schedule |
| v0.1.2 | `83ccda3` | 2025-06-21T20:01:55+01:00 | test: point tests at current prompt and utils API |
| v0.1.2 | `fd48811` | 2025-06-22T14:46:19+01:00 | style: format prompts module with black |
| v0.1.2 | `545f8b6` | 2025-06-22T21:14:43+01:00 | ci: add lint and test workflow |
| v0.1.2 | `433f524` | 2025-06-28T09:31:53+01:00 | ci: add package build check |
| v0.1.2 | `a687c90` | 2025-06-28T16:31:22+01:00 | ci: add tag-triggered release workflow |
| v0.1.2 | `10caf95` | 2025-06-29T21:05:36+01:00 | chore: bump version to 0.1.2 |
| v0.1.2 | `e271bab` | 2025-06-29T22:40:00+01:00 | ci: run Python 3.9 tests via uv (3.9 missing on hosted runners) |
| v0.2.0 | `64d3a2d` | 2025-07-05T19:18:16+01:00 | fix: write review to bare filenames without crashing |
| v0.2.0 | `6341836` | 2025-07-06T15:49:44+01:00 | fix: resolve .env from precedence chain, not package path |
| v0.2.0 | `8ecfe52` | 2025-07-12T15:43:18+01:00 | fix: validate recommendation against allowed options |
| v0.2.0 | `6e87f9a` | 2025-07-13T14:00:53+01:00 | fix: tolerate heading variants in review parser |
| v0.2.0 | `de1f9db` | 2025-07-19T15:36:32+01:00 | fix: strip think blocks from review and specialty output |
| v0.2.0 | `6193411` | 2025-07-20T22:13:55+01:00 | fix: stop truncating valid review lines at false markers |
| v0.2.0 | `77c0d73` | 2025-07-26T15:43:34+01:00 | fix: correct default model tag and align README |
| v0.2.0 | `44cc40c` | 2025-07-27T20:44:11+01:00 | fix: guard numeric config values against bad input |
| v0.2.0 | `892d639` | 2025-08-02T21:35:09+01:00 | feat: configurable timeout and HTTP status reporting |
| v0.2.0 | `b8b7d35` | 2025-08-03T10:02:57+01:00 | chore: add MIT license and quiet default logging |
| v0.2.0 | `2f1669b` | 2025-08-09T09:04:27+01:00 | chore: add changelog and bump version to 0.2.0 |
| v0.2.0 | last commit on `release/v0.2` | 2025-08-09T20:15:00+01:00 | docs: add Docusaurus site (install, quickstart, providers, venues, CLI, API, privacy, changelog) |
| v0.3 | `8b92bdd` | 2025-08-16T14:06:49+01:00 | feat: set num_ctx and add token budget |
| v0.3 | `e3c9ea6` | 2025-08-23T15:09:37+01:00 | feat: split long papers into chunks and merge reviews |
| v0.3 | `6f89d99` | 2025-08-30T11:12:08+01:00 | feat: provider abstraction (Ollama, OpenAI-compatible) |
| v0.3 | `89da418` | 2025-09-07T15:24:15+01:00 | feat: cloud API provider adapters |
| v0.3 | `1f9e43e` | 2025-09-14T11:51:27+01:00 | docs: document providers and long-paper behaviour |
| v0.3 | `f023e37` | 2025-09-21T19:09:21+01:00 | chore: bump version to 0.3 |
| v0.3 | `f9b4195` | 2025-09-21T20:20:00+01:00 | docs: record exact commit schedule for v0.3 |
| v0.4 | `a35220c` | 2025-10-04T09:46:20+01:00 | feat: venue profiles from pasted text (--venue-file) |
| v0.4 | `863a896` | 2025-10-18T21:38:18+01:00 | feat: prompt builder with evidence links |
| v0.4 | `ed1a44d` | 2025-11-01T21:49:21+01:00 | feat: prompt-injection delimiters and tests |
| v0.4 | `46a58ed` | 2025-11-16T10:49:15+01:00 | fix: stop reference section at appendix boundary |
| v0.4 | `24aeb98` | 2025-11-30T14:58:15+01:00 | feat: reference checks wired into review output |
| v0.4 | `490d4aa` | 2025-12-14T10:05:57+01:00 | chore: bump version to 0.4 |
| v0.4 | `fe85faa` | 2025-12-14T20:20:00+01:00 | docs: record exact commit schedule for v0.4 |
| v0.5 | `f3e16c7` | 2026-02-07T09:29:05+01:00 | feat: public Python API |
| v0.5 | `fb7fe9e` | 2026-02-21T14:07:16+01:00 | feat: CLI config subcommand and --quiet option |
| v0.5 | `6d8df9c` | 2026-03-08T19:01:43+01:00 | feat: local web UI skeleton |
| v0.5 | `88718ed` | 2026-03-28T22:05:39+01:00 | docs: API and CLI reference |
| v0.5 | `fd5eafa` | 2026-04-12T16:08:05+01:00 | chore: bump version to 0.5 |
| v0.6 | `731ad94` | 2026-06-06T22:41:26+01:00 | feat: venue fit scoring and format checks |
| v0.6 | `07b9450` | 2026-06-13T21:40:05+01:00 | feat: DOCX and LaTeX input |
| v0.6 | `1f3f7a9` | 2026-06-21T22:33:49+01:00 | feat: OCR for scanned PDFs with clear reporting |
| v0.6 | `d91d569` | 2026-06-28T09:43:43+01:00 | feat: Arabic and French prompt and output support |
| v0.6 | `a59f047` | 2026-07-11T21:13:50+01:00 | chore: bump version to 0.6 |
| v0.6 | `f3d57e1` | 2026-07-12T20:47:19+01:00 | build: make python-docx a core dependency |
| v0.7 | `39ad3e4` | 2026-07-25T11:20:55+01:00 | feat: multi-reviewer personas (--reviewers 1-4) |
| v0.7 | `879bf55` | 2026-08-01T09:59:41+01:00 | feat: verification pass for quotes and paragraph markers |
| v0.7 | `af34143` | 2026-08-09T22:32:44+01:00 | feat: novelty claim listing and citation string checks |
| v0.7 | `d737b4a` | 2026-08-22T15:23:18+01:00 | chore: bump version to 0.7 and document review checks |
| v0.8 | `bda46b4` | 2026-09-05T22:37:01+01:00 | feat: revision plan generation from weaknesses (--plan-out) |
| v0.8 | `217df43` | 2026-09-06T10:30:08+01:00 | feat: re-review loop using the previous revision plan (--previous-plan) |
| v0.8 | `5f3fb58` | 2026-09-12T16:37:06+01:00 | feat: response letter generation (peersight letter) |
| v0.8 | `7aba9dc` | 2026-09-13T15:05:23+01:00 | feat: batch review of a folder of papers (peersight batch) |
| v0.8 | `ffd4aad` | 2026-09-19T11:02:56+01:00 | chore: bump version to 0.8 and document the revision workflow |
| v0.9 | `9c988e7` | 2026-12-12T21:14:09+01:00 | feat: provider token accounting, TPM pacing and 429 retries |
| v0.9 | `ea17a09` | 2026-12-13T10:37:52+01:00 | feat: evaluation harness with PeerRead sample, resumable runner and scoring |
| v0.9 | `4236df9` | 2026-12-13T16:21:33+01:00 | test: evaluation unit tests for the license gate, 429 fallback and scoring |
| v0.9 | `5f49ca1` | 2026-12-13T21:08:44+01:00 | ci: manual evaluation workflow with license gate |
| v0.9 | `7bfd931` | 2026-12-19T11:26:17+01:00 | fix(web): refuse cross-site POST requests to the local web UI |
| v0.9 | `7965eca` | 2026-12-19T17:43:05+01:00 | docs: security audit findings and a security page |
| v0.9 | `e079577` | 2026-12-19T21:55:38+01:00 | docs: evaluation page, feature freeze policy and sidebar entries |
| v0.9 | `6e31285` | 2026-12-20T10:12:26+01:00 | chore: bump version to 0.9.0 and changelog entry |

## Planned timestamps (not yet created)

| Version | Planned timestamp | Planned subject |
|---|---|---|
| v0.1.2 | `e271bab` | 2025-06-29T22:40:00+01:00 | tagged; PR #23 open |
