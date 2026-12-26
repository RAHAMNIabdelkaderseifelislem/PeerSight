---
sidebar_position: 12
title: Docker
---

# Docker

The repository includes a `Dockerfile` that packages the command-line tool and the local web UI in one image. The image contains no language model. It connects to a model in one of two ways: an Ollama server running on the host, or a cloud provider with an API key.

## Pull the published image

Each version tag is published to GitHub Container Registry for `linux/amd64` and `linux/arm64`:

```bash
docker pull ghcr.io/rahamniabdelkaderseifelislem/peersight:1.1.1
```

Tags are `1.1.1`, `1.1`, and `latest` (latest version only).

## Build

```bash
docker build -t peersight:1.1.1 .
```

## Command line

Mount the folder that holds your papers at `/papers`. The container runs in that folder.

```bash
docker run --rm \
  -e OLLAMA_API_URL=http://host.docker.internal:11434/api/generate \
  -e OLLAMA_MODEL=llama3:latest \
  -v "$PWD/papers:/papers" \
  peersight:1.1.1 paper.txt --json -o review.json
```

On Linux, `host.docker.internal` may not resolve. Add `--add-host=host.docker.internal:host-gateway` to the command, or use the host's network address.

With a cloud provider, pass the provider and key instead:

```bash
docker run --rm \
  -e PEERSIGHT_PROVIDER=anthropic \
  -e ANTHROPIC_API_KEY \
  -e PEERSIGHT_MODEL=<model-name> \
  -v "$PWD/papers:/papers" \
  peersight:1.1.1 paper.pdf
```

`-e ANTHROPIC_API_KEY` without a value copies the variable from your shell, so the key does not appear in the command history.

## Web UI

```bash
docker run --rm -p 127.0.0.1:8765:8765 \
  -e OLLAMA_API_URL=http://host.docker.internal:11434/api/generate \
  peersight:1.1.1 web --host 0.0.0.0
```

Open `http://localhost:8765/`. The example publishes the port on the host's loopback address only (`127.0.0.1`), so other machines on your network cannot reach it. The server listens on all interfaces inside the container so that the published port works. Requests are still accepted only when the `Host` header is a local name, so the UI is not reachable under other host names. Do not publish the port on a public address: anyone who can reach it can send papers to your model.

## What the image does

- Based on `python:3.12-slim`, with the package installed from the repository source.
- Runs as a non-root user (UID 10001).
- Sets `/papers` as the working directory, so relative paths refer to the mounted folder.
- Default command: `peersight --help`.

## Configuration

Every setting in [Configuration](./install) and [Providers](./providers) can be passed with `-e`. A `.env` file is not copied into the image (the build ignores it), so keep keys in the environment or in `-e` flags.
