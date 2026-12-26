# PeerSight

**An AI pre-review for academic papers.** PeerSight reads a manuscript, asks a language model for a structured review, checks the review against the paper, and produces a revision plan you can work through before you submit.

[![CI](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/actions/workflows/ci.yml/badge.svg)](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-peersight--docs.vercel.app-1a56db)](https://peersight-docs.vercel.app)
[![Release](https://img.shields.io/github/v/release/RAHAMNIabdelkaderseifelislem/PeerSight?sort=semver)](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/releases)
[![Container](https://img.shields.io/badge/container-ghcr.io-2496ed?logo=docker&logoColor=white)](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/pkgs/container/peersight)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.9%20%7C%203.12%20%7C%203.13-blue)

**📖 Documentation: [peersight-docs.vercel.app](https://peersight-docs.vercel.app)**
· [Quick start](https://peersight-docs.vercel.app/quickstart)
· [Web app](https://peersight-docs.vercel.app/gui)
· [Architecture](https://peersight-docs.vercel.app/architecture)
· [Python API](https://peersight-docs.vercel.app/api)
· [Docker](https://peersight-docs.vercel.app/docker)
· [Changelog](https://peersight-docs.vercel.app/changelog)

PeerSight is a pre-review tool, not a replacement for expert review. Its output is an automated first read to help you find weaknesses before a reviewer does.

- **Documentation:** [peersight-docs.vercel.app](https://peersight-docs.vercel.app) covers installation, providers, venue checks, the revision workflow, the web app, the API, Docker, and the architecture. The source is in [`website/`](website/).
- **Architecture:** [peersight-docs.vercel.app/architecture](https://peersight-docs.vercel.app/architecture) explains the pipeline, each component, and why it is there.
- **Changes:** see [CHANGELOG.md](CHANGELOG.md).
- **Security:** see [SECURITY.md](SECURITY.md). **Contributing:** see [CONTRIBUTING.md](CONTRIBUTING.md).

## Features

| Area | What it does |
| --- | --- |
| **Review** | Summary, strengths, weaknesses, and a recommendation (Accept, Minor Revision, Major Revision, Reject). Output as Markdown text or JSON. |
| **Input** | `.txt`, `.pdf` (text layer), `.docx`, `.tex`, and `.latex`. Scanned PDFs are detected; OCR is optional. |
| **Long papers** | Papers longer than the model's context window are condensed section by section before review. |
| **Evidence** | Paragraphs are numbered, and the review must cite them. Citations that point outside the paper are reported. |
| **Verification** | Quoted passages are checked against the paper (case and whitespace normalised). The check uses no model. |
| **Venue fit** | Checks a paper against a venue profile you write (page limit, anonymity, and similar). Unknown checks are reported as unknown, not guessed. |
| **Citations and novelty** | In-text citations are matched to the reference list. Novelty claims are listed for you to verify. |
| **Reviewer panel** | Up to four reviewers with different focus areas, each a separate model call. |
| **Revision workflow** | Builds a numbered revision plan from the weaknesses, re-reviews a revised paper against that plan, and drafts a response-to-reviewers letter. |
| **Batch** | Reviews a folder of papers and writes a `summary.csv`. |
| **Interfaces** | Command line, a Python API (`peersight.review`), and a local web app with upload, results, verification, and a revision editor. |
| **Providers** | Ollama (local, default), any OpenAI-compatible API, and Anthropic. |

## Quick start

Install from [PyPI](https://pypi.org/project/peersight/):

```bash
python -m venv .venv && source .venv/bin/activate
pip install peersight
```

This installs the command line, the Python API, and the local web app (`peersight web`). To work from source, see [Development](https://peersight-docs.vercel.app/development).

Run a local model with [Ollama](https://ollama.com) and review a paper:

```bash
ollama pull llama3
peersight paper.pdf -o review.md
```

Check the effective configuration (API keys are shown as set or not set, never their values):

```bash
peersight config
```

## Usage

### Command line

```bash
peersight paper.txt                                  # text review to stdout
peersight paper.pdf --json -o review.json            # JSON to a file
peersight paper.tex --venue-file venue.txt --check-citations --check-novelty
peersight paper.txt --reviewers 3 --review-language fr
```

Revision workflow:

```bash
peersight draft.txt --plan-out plan.json                      # round 1: review and plan
peersight revised.txt --previous-plan plan.json -o round2.md  # round 2: re-review against the plan
peersight letter plan.json --title "My paper" -o response.md  # response-to-reviewers draft
```

Batch and the local web app:

```bash
peersight batch ./papers --out-dir ./reviews --reviewers 2
peersight web                                        # local web app: http://127.0.0.1:8765/
```

Run `peersight --help` for every option.

### Python API

```python
import peersight

result = peersight.review("paper.txt", venue_file="venue.txt")
print(result["recommendation"])
```

`review()` returns a dictionary. It raises `peersight.ReviewError` if no review could be produced. See the [API reference](website/docs/api.md) for the stability policy.

## Configuration

PeerSight reads environment variables, and a `.env` file if it finds one (`PEERSIGHT_ENV` names an explicit file). A malformed numeric value falls back to its default instead of stopping the program.

```dotenv
PEERSIGHT_PROVIDER=ollama          # ollama | openai | anthropic
OLLAMA_API_URL=http://localhost:11434/api/generate
OLLAMA_MODEL=llama3:latest
OLLAMA_TIMEOUT=120                 # seconds per request

# Cloud providers (optional). Keys are read from the environment only.
PEERSIGHT_MODEL=
PEERSIGHT_OPENAI_BASE_URL=https://api.openai.com/v1
PEERSIGHT_API_KEY=
ANTHROPIC_API_KEY=

PEERSIGHT_CONTEXT_TOKENS=8192      # the model's context window
PEERSIGHT_TPM_LIMIT=0              # tokens per minute; 0 disables pacing
```

The full list is in the [provider guide](website/docs/providers.md).

## Docker

```bash
docker pull ghcr.io/rahamniabdelkaderseifelislem/peersight:1.1.2
docker run --rm -v "$PWD/papers:/papers" ghcr.io/rahamniabdelkaderseifelislem/peersight:1.1.2 paper.txt --json
docker run --rm -p 127.0.0.1:8765:8765 ghcr.io/rahamniabdelkaderseifelislem/peersight:1.1.2 web --host 0.0.0.0
```

The image is published by the `Docker image` workflow for each version tag, for `linux/amd64` and `linux/arm64`. To build it yourself, run `docker build -t peersight:1.1.2 .`.

The image contains no model. Point `OLLAMA_API_URL` at an Ollama server on the host, or pass a cloud provider key with `-e`. The container runs as a non-root user. The example publishes the web app on the host's loopback address only.

## Privacy and security

- **Where the paper goes.** With Ollama running on your machine, the paper stays there. A remote Ollama server, or any cloud provider, receives the paper text. Read that service's terms before you submit an unpublished manuscript.
- **Untrusted paper text.** A paper can contain instructions aimed at the reviewer. Each prompt wraps the paper in boundary tags with a random token, and suspicious phrases are logged.
- **Local web app.** It binds to `127.0.0.1`, refuses requests with a non-local `Host` header and requests from other websites, accepts only JSON writes, and keeps reviews in memory for the session.
- **Keys.** API keys come from the environment only. They are not written to logs, files, or output.

The security audit and its findings are in [`docs/SECURITY_AUDIT.md`](docs/SECURITY_AUDIT.md).

## Evaluation status

The repository contains an evaluation harness in [`evaluation/`](evaluation/README.md). It samples papers with known venue decisions from the public PeerRead dataset (ICLR 2017) and runs the review pipeline on them.

**No accuracy figure is published for PeerSight.** The harness, its tests, and its license gate are in place. Results are not committed and are not reported until the data license is confirmed and the run is complete. Treat any output as an unvalidated pre-review.

## Development

```bash
pip install -e ".[dev]"
pytest                                      # tests and coverage (gate: 80%)
ruff check . && black --check .            # lint and format
python -m build && twine check dist/*      # distribution check
```

The project uses stacked version branches, one pull request and one tag per version, and a strict merge gate between versions. See [`docs/ROADMAP.md`](docs/ROADMAP.md) and [`website/docs/development.md`](website/docs/development.md).

## Project status

> **History note.** v0.2 to v1.0 were pushed, and their pull requests opened and merged, on 26 December 2026. Commit dates before v1.0 were set manually and should not be read as a development timeline.

PeerSight is at **version 1.1.2**. The public API (`peersight.review`, `peersight.ReviewError`), the command-line options, and the JSON output keys are stable within the 1.x line. Changes to them go through a major version.

## License

MIT. See [LICENSE](LICENSE).
