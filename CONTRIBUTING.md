# Contributing to PeerSight

Thank you for helping. PeerSight is a pre-review tool for academic papers, so changes must keep its output honest: no invented quotes, no unverified claims, and no accuracy figures without a source.

## Setup

```bash
git clone https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight.git
cd PeerSight
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
```

The full developer guide, including the test layout and the docs site, is at [peersight-docs.vercel.app/development](https://peersight-docs.vercel.app/development).

## Before you open a pull request

```bash
pytest --cov=peersight     # must pass; coverage gate is 80%
ruff check .
black --check .
```

For documentation changes, also build the docs site:

```bash
cd website && npm install && npm run build
```

## Pull requests

- Target `master`. Keep one change per pull request.
- Describe what changed and why. Link the issue it closes.
- Add a line to `CHANGELOG.md` under `Unreleased` for anything a user would notice.
- Do not commit papers, API keys, or review outputs. The `.gitignore` covers the usual cases; check `git status` before you commit.

## Reporting bugs and security problems

- Bugs and feature requests: open an issue with the version, the command you ran, and the output (remove any paper text or keys first).
- Security problems: do not open a public issue. Follow [SECURITY.md](SECURITY.md).

## Licence

By contributing, you agree that your contribution is released under the MIT licence in [LICENSE](LICENSE).
