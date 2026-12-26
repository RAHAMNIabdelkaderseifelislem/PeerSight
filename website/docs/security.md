---
sidebar_position: 11
---

# Security

PeerSight is a local tool. Here is how it handles keys, data, and the local web UI.

- **API keys** are read from environment variables (or a `.env` file you control). They are not stored by PeerSight and not written to logs.
- **Paper text** goes only to the provider you choose. The Ollama provider keeps it on your machine.
- **The local web app** (`peersight web`, see [Web app (GUI)](./gui)) listens on `127.0.0.1` only. It refuses requests with a non-local Host header and requests from other websites. Its writes must be JSON, so an HTML form on another site cannot send them.
- **Model output** is shown as plain text (`textContent`), never as HTML, and a Content Security Policy limits the page to its own scripts.
- **Reviews are kept in memory** for the session and are not written to disk. Uploaded papers go to a temporary folder that is deleted after the review.

The v0.9 security audit and its findings are in the repository at [`docs/SECURITY_AUDIT.md`](https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight/blob/master/docs/SECURITY_AUDIT.md). Report a security problem through a GitHub issue marked `security`.
