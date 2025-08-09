---
sidebar_position: 4
---

# Providers

## Available today

| Provider | Status | Configuration |
| --- | --- | --- |
| Ollama (local) | Available | `OLLAMA_API_URL`, `OLLAMA_MODEL` |

Settings you can change for Ollama:

| Setting | Default | Notes |
| --- | --- | --- |
| `OLLAMA_MODEL` | `llama3:latest` | Any model you have pulled with Ollama |
| `OLLAMA_API_URL` | `http://localhost:11434/api/generate` | Ollama generate endpoint |
| `OLLAMA_TEMPERATURE` | `0.7` | Invalid values fall back to the default with a warning |
| `OLLAMA_TOP_K` / `OLLAMA_TOP_P` | unset | Passed to Ollama only when set |
| `OLLAMA_TIMEOUT` | `120` | Seconds to wait for one response |

## Planned

- OpenAI-compatible endpoints and cloud APIs (planned for v0.3). No cloud API is supported today.
- Long-paper chunking and a context-size setting (planned for v0.3).
