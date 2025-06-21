# Verified Issue List

Each issue below was verified against the code before being opened on GitHub
(see the issue body for the file/line evidence). Severity labels:
`severity:critical`, `severity:high`, `severity:other`.

Status values: **open** (not yet fixed), **fixed in vX.Y.Z** (merged and tagged).

| # | Severity | Target | Title | Status |
|---|---|---|---|---|
| [#2](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/2) | Critical | v0.3 | num_ctx is never sent to the LLM | open |
| [#3](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/3) | Critical | v0.3 | No chunking or token budget for long papers | open |
| [#4](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/4) | Critical | v0.2 (test fix started in v0.1.2) | 6 tests call functions that were removed | open |
| [#5](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/5) | Critical | v0.2 | `<think>` reasoning text can leak into the review | open |
| [#6](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/6) | Critical | v0.2 | `-o review.md` crashes on save | open |
| [#7](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/7) | Critical | v0.2 | .env not found after `pip install` | open |
| [#8](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/8) | High | v0.2 | Recommendation value is not validated | open |
| [#9](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/9) | High | v0.2 | Brittle heading parser for review sections | open |
| [#10](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/10) | High | v0.2 | Wrong default model tag | open |
| [#11](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/11) | High | v0.3 | HTTP status code is lost on request errors | open |
| [#12](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/12) | High | v0.3 | LLM request timeout is hard-coded to 120s | open |
| [#13](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/13) | High | v0.6 | Scanned PDFs are silently treated as empty | open |
| [#14](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/14) | High | v0.2 | Specialty output keeps `<think>` text | open |
| [#15](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/15) | High | v0.4 | No prompt-injection defence for paper text | open |
| [#16](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/16) | High | v0.2 | Valid review text is truncated at false end-markers | open |
| [#17](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/17) | Other | v0.4 | Reference check is extracted but never used | open |
| [#18](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/18) | Other | v0.4 | Reference section absorbs appendices | open |
| [#19](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/19) | Other | v0.2 | Noisy INFO logging by default | open |
| [#20](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/20) | Other | v0.2 | Config crashes at import on bad env values | open |
| [#21](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/21) | Other | v0.1.2 (CI) + v0.2 (LICENSE, CHANGELOG) | No LICENSE, CI workflow, or changelog | open |
| [#22](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/issues/22) | Other | v0.2 | README and `--help` are outdated | open |

## Verification notes

- **#4:** `pytest` on the original commit: `6 failed, 27 passed`. Failing tests:
  `test_prompts.py::test_format_review_prompt_basic`,
  `test_prompts.py::test_format_review_prompt_empty_content`,
  `test_utils.py::test_read_text_file_success`,
  `test_utils.py::test_read_text_file_not_found`,
  `test_utils.py::test_read_text_file_different_encoding_success`,
  `test_utils.py::test_read_text_file_wrong_encoding_fails`.
  The test call sites were updated in `release/v0.1.2`; see that branch for the diff.
- **#6** and **#20** were reproduced directly in the sandbox (see issue bodies).
- Other issues were confirmed by reading the code paths cited in each issue.
