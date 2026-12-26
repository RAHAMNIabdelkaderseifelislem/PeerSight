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

The latest PyPI release is 1.0.0. It has the command line and the Python API, but not the local web app, which was added in 1.1.0. For the web app, install from a source checkout or use the Docker image:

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
