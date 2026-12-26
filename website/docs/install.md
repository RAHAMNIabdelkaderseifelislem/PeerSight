---
sidebar_position: 2
---

# Install

## Requirements

- Python 3.9 or newer
- [Ollama](https://ollama.com) running locally, with a model pulled (for example `ollama pull llama3`)

## Install from PyPI

```bash
pip install peersight
```

This installs the command line, the Python API, and the local web app (`peersight web`). The Docker image is an alternative, see [Docker](./docker).

For development, install with the test tools:

```bash
pip install -e ".[dev]"
python -m pytest -q
```

Check the install:

```bash
peersight --version
```
