---
sidebar_position: 2
---

# Install

## Requirements

- Python 3.9 or newer
- [Ollama](https://ollama.com) running locally, with a model pulled (for example `ollama pull llama3`)

## Install from PyPI

PeerSight is not published on PyPI yet. Install from a source checkout:

```bash
git clone https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight.git
cd PeerSight
pip install .
```

For development, install with the test tools:

```bash
pip install -e ".[dev]"
python -m pytest -q
```

Check the install:

```bash
peersight --version
```
