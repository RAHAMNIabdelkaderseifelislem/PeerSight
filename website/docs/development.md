---
sidebar_position: 13
title: Development
---

# Development

This page is for people who want to change PeerSight. For how the tool works, read the [architecture](./architecture).

## Set up

```bash
git clone https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight.git
cd PeerSight
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Checks

Run these before opening a pull request. CI runs the same commands.

```bash
pytest                              # tests; the coverage gate (80%) is set in pyproject.toml
pytest --cov=peersight              # tests with a coverage report
ruff check . && black --check .     # lint and format
python -m build && twine check dist/*
```

The tests do not call any model or network service. Provider calls are replaced with mocks, so the suite runs offline.

## Layout

| Path | Contents |
| --- | --- |
| `src/peersight/` | The package. `core.py` coordinates the pipeline; see the [architecture](./architecture). |
| `tests/` | Unit and regression tests, one module per feature. |
| `website/` | This documentation site (Docusaurus). |
| `evaluation/` | The evaluation harness, with its own tests and README. Results are not committed. |
| `docs/` | Project documents: roadmap, issue list, commit schedule, security audit, feature freeze. |

## Versions and releases

- Each version has its own branch (`release/vX.Y`), stacked on the previous one.
- Each version is merged through one pull request, and each merge is tagged `vX.Y.Z`.
- A version starts only after the previous pull request is merged.
- Changes are committed in small conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`).
- Every release updates `CHANGELOG.md` and the version in `pyproject.toml` and `src/peersight/__init__.py`.

The public API and the JSON output keys are stable within a major version. See the [API page](./api).

## Documentation site

The site is built from `website/` and deployed to Vercel. Build it locally with:

```bash
cd website
npm install
npm run build
```

Every internal link must resolve, because the build is configured to fail on broken links.

## Contributing

Open an issue first for a change of behaviour. Keep changes small, add a test for each fix, and keep the feature set within the version you are working on. Security problems should be reported through a GitHub issue labelled `security`.
