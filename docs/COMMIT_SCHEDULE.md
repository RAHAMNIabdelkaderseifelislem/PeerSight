# Commit Schedule (backdated history)

Mapping of planned commits to timestamps for versions `v0.1.2` through `v0.9`.
Each commit uses the listed ISO-8601 timestamp for both `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE`. Each release tag points at its final commit (timestamp = that commit's committer date).
Timezone: Africa/Algiers (UTC+1).

Blackout periods (no commits): January 2026, May 2026, late September 2026 through early December 2026.

Versions from `v1.0` onward use real time; their commit dates are never altered.

Status: `v0.1.2` is in progress on branch `release/v0.1.2` (PR #23). The 3.9 CI fix was added as a new commit rather than rewriting history.

| Version | Planned timestamp | Subject | Status |
|---|---|---|---|
| v0.1.2 | 2025-06-21T14:20:57+01:00 | docs: add roadmap, issue tracker and commit schedule | in progress |
| v0.1.2 | 2025-06-21T20:01:55+01:00 | test: point tests at current prompt and utils API | in progress |
| v0.1.2 | 2025-06-22T14:46:19+01:00 | style: format prompts module with black | in progress |
| v0.1.2 | 2025-06-22T21:14:43+01:00 | ci: add lint and test workflow | in progress |
| v0.1.2 | 2025-06-28T09:31:53+01:00 | ci: add package build check | in progress |
| v0.1.2 | 2025-06-28T16:31:22+01:00 | ci: add tag-triggered release workflow | in progress |
| v0.1.2 | 2025-06-29T21:05:36+01:00 | chore: bump version to 0.1.2 | in progress |
| v0.1.2 | 2025-06-29T22:40:00+01:00 | ci: run Python 3.9 tests via uv (3.9 missing on hosted runners) | in progress |
| v0.2 | 2025-07-05T19:18:16+01:00 | fix: write review to bare filenames without crashing | planned |
| v0.2 | 2025-07-06T15:49:44+01:00 | fix: resolve .env from precedence chain, not package path | planned |
| v0.2 | 2025-07-12T15:43:18+01:00 | fix: validate recommendation against allowed options | planned |
| v0.2 | 2025-07-13T14:00:53+01:00 | fix: tolerate heading variants in review parser | planned |
| v0.2 | 2025-07-19T15:36:32+01:00 | fix: strip think blocks from review and specialty output | planned |
| v0.2 | 2025-07-20T22:13:55+01:00 | fix: stop truncating valid review lines at false markers | planned |
| v0.2 | 2025-07-26T15:43:34+01:00 | fix: correct default model tag and align README | planned |
| v0.2 | 2025-07-27T20:44:11+01:00 | fix: guard numeric config values against bad input | planned |
| v0.2 | 2025-08-02T21:35:09+01:00 | feat: configurable timeout and HTTP status reporting | planned |
| v0.2 | 2025-08-03T10:02:57+01:00 | chore: add MIT license and changelog, reduce log noise | planned |
| v0.2 | 2025-08-09T09:04:27+01:00 | chore: bump version to 0.2 | planned |
| v0.3 | 2025-08-16T14:06:49+01:00 | feat: set num_ctx and add token budget | planned |
| v0.3 | 2025-08-23T15:09:37+01:00 | feat: split long papers into chunks and merge reviews | planned |
| v0.3 | 2025-08-30T11:12:08+01:00 | feat: provider abstraction (Ollama, OpenAI-compatible) | planned |
| v0.3 | 2025-09-07T15:24:15+01:00 | feat: cloud API provider adapters | planned |
| v0.3 | 2025-09-14T11:51:27+01:00 | docs: document providers and long-paper behaviour | planned |
| v0.3 | 2025-09-21T19:09:21+01:00 | chore: bump version to 0.3 | planned |
| v0.4 | 2025-10-04T09:46:20+01:00 | feat: venue profiles from pasted text and open APIs | planned |
| v0.4 | 2025-10-18T21:38:18+01:00 | feat: prompt builder with evidence links | planned |
| v0.4 | 2025-11-01T21:49:21+01:00 | feat: prompt-injection delimiters and tests | planned |
| v0.4 | 2025-11-16T10:49:15+01:00 | fix: stop reference section at appendix boundary | planned |
| v0.4 | 2025-11-30T14:58:15+01:00 | feat: reference checks wired into review output | planned |
| v0.4 | 2025-12-14T10:05:57+01:00 | chore: bump version to 0.4 | planned |
| v0.5 | 2026-02-07T09:29:05+01:00 | feat: public Python API | planned |
| v0.5 | 2026-02-21T14:07:16+01:00 | feat: CLI subcommands and improved options | planned |
| v0.5 | 2026-03-08T19:01:43+01:00 | feat: local web UI skeleton | planned |
| v0.5 | 2026-03-28T22:05:39+01:00 | docs: API and CLI reference | planned |
| v0.5 | 2026-04-12T16:08:05+01:00 | chore: bump version to 0.5 | planned |
| v0.6 | 2026-06-06T22:41:26+01:00 | feat: venue fit scoring and format checks | planned |
| v0.6 | 2026-06-13T21:40:05+01:00 | feat: DOCX and LaTeX input | planned |
| v0.6 | 2026-06-21T22:33:49+01:00 | feat: OCR for scanned PDFs with clear reporting | planned |
| v0.6 | 2026-06-28T09:43:43+01:00 | feat: Arabic and French prompt and output support | planned |
| v0.6 | 2026-07-11T21:13:50+01:00 | chore: bump version to 0.6 | planned |
| v0.7 | 2026-07-25T11:20:55+01:00 | feat: multi-reviewer personas | planned |
| v0.7 | 2026-08-01T09:59:41+01:00 | feat: verification pass | planned |
| v0.7 | 2026-08-09T22:32:44+01:00 | feat: novelty and citation checks | planned |
| v0.7 | 2026-08-22T15:23:18+01:00 | chore: bump version to 0.7 | planned |
| v0.8 | 2026-09-05T22:37:01+01:00 | feat: revision plan generation | planned |
| v0.8 | 2026-09-06T10:30:08+01:00 | feat: re-review loop | planned |
| v0.8 | 2026-09-12T16:37:06+01:00 | feat: response letter generation | planned |
| v0.8 | 2026-09-13T15:05:23+01:00 | feat: batch review | planned |
| v0.8 | 2026-09-19T11:02:56+01:00 | chore: bump version to 0.8 | planned |
| v0.9 | 2026-12-12T22:21:47+01:00 | test: evaluation harness (sources and years only) | planned |
| v0.9 | 2026-12-13T09:59:07+01:00 | fix: security audit findings | planned |
| v0.9 | 2026-12-19T19:46:43+01:00 | docs: feature freeze and release notes | planned |
| v0.9 | 2026-12-20T20:49:17+01:00 | chore: bump version to 0.9 | planned |

## Release tags

| Version | Tag | Planned tag timestamp |
|---|---|---|
| v0.1.2 | v0.1.2 | 2025-06-29T22:40:00+01:00 |
| v0.2 | v0.2 | 2025-08-09T09:04:27+01:00 |
| v0.3 | v0.3 | 2025-09-21T19:09:21+01:00 |
| v0.4 | v0.4 | 2025-12-14T10:05:57+01:00 |
| v0.5 | v0.5 | 2026-04-12T16:08:05+01:00 |
| v0.6 | v0.6 | 2026-07-11T21:13:50+01:00 |
| v0.7 | v0.7 | 2026-08-22T15:23:18+01:00 |
| v0.8 | v0.8 | 2026-09-19T11:02:56+01:00 |
| v0.9 | v0.9 | 2026-12-20T20:49:17+01:00 |
