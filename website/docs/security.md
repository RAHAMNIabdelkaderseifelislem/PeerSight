---
sidebar_position: 11
---

# Security

PeerSight is a local tool. Here is how it handles keys, data, and the local web UI.

- **API keys** are read from environment variables (or a `.env` file you control). They are not stored by PeerSight and not written to logs.
- **Paper text** goes only to the provider you choose. The Ollama provider keeps it on your machine.
- **The local web UI** (`peersight web`) listens on `127.0.0.1` only. It refuses requests with a non-local Host header, and it refuses form posts from other websites (v0.9.0).
- **Model output** is HTML-escaped before it is shown in the web UI.

The v0.9 security audit and its findings are in the repository at [`docs/SECURITY_AUDIT.md`](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/blob/master/docs/SECURITY_AUDIT.md). Report a security problem through a GitHub issue marked `security`.
