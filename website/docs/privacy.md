---
sidebar_position: 8
---

# Privacy

- PeerSight sends the paper text to the Ollama endpoint set in `OLLAMA_API_URL`. By default this is `localhost`, so the text stays on your machine. If you point it at a remote server, the text goes to that server.
- PeerSight does not include analytics or telemetry in the code.
- `--search` opens a search page in your web browser with the paper title. Your browser then contacts that search engine.
- Reviews are written only where you choose with `-o`.
- Logs go to the terminal. Default output shows warnings only.
