# Feature freeze (from v0.9.0)

From v0.9.0 until v1.0, PeerSight accepts only:

- Bug fixes, with a regression test for each.
- Security fixes, with the finding recorded in `docs/SECURITY_AUDIT.md`.
- Documentation and release-process changes.
- Changes needed to pass the test suite, lint, and the docs build on Python 3.9, 3.12, and 3.13.

Not accepted until v1.0: new CLI flags, new providers, new output formats, new
review features, and changes to the review prompt or output format. A change
to the prompt would make the earlier results of the evaluation pipeline
incomparable, so it needs a new evaluation run and a separate decision.

Exceptions need a written reason in the pull request and an entry in
`CHANGELOG.md`.
