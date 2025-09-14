---
sidebar_position: 8
---

# Privacy

- With the default `ollama` provider, the paper text goes to the endpoint in `OLLAMA_API_URL`. By default this is `localhost`, so the text stays on your machine. If you point it at a remote server, the text goes to that server.
- With `openai` or `anthropic`, the paper text goes to that provider's servers, under its terms. Do not send unpublished or confidential work to a cloud provider unless you accept that.
- API keys are read from environment variables and are not written to logs or review output.
- PeerSight does not include analytics or telemetry in the code.
- Long papers are split and condensed; the condensed notes are sent to the same provider as the paper itself.
- `--search` opens a search page in your web browser with the paper title. Your browser then contacts that search engine.
- Reviews are written only where you choose with `-o`.
- Logs go to the terminal. Default output shows warnings only.
