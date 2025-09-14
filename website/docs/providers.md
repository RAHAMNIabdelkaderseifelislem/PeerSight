---
sidebar_position: 4
---

# Providers

PeerSight can send prompts to a local model or to a cloud API. Choose one with `--provider` or `PEERSIGHT_PROVIDER`.

## Available providers

| Provider | Where it runs | Select with | Keys and settings |
| --- | --- | --- | --- |
| `ollama` (default) | Your machine, through Ollama | `--provider ollama` | `OLLAMA_API_URL`, `OLLAMA_MODEL` |
| `openai` | Any OpenAI-compatible `/chat/completions` API | `--provider openai` | `PEERSIGHT_API_KEY` (or `OPENAI_API_KEY`), `PEERSIGHT_OPENAI_BASE_URL`, `--model` or `PEERSIGHT_MODEL` |
| `anthropic` | Anthropic Messages API (cloud) | `--provider anthropic` | `ANTHROPIC_API_KEY` (or `PEERSIGHT_API_KEY`), `--model` or `PEERSIGHT_MODEL` |

:::caution Cloud providers receive your paper
With `openai` or `anthropic`, the full paper text (or its condensed notes, for long papers) is sent to that company's servers. Use a local provider for unpublished work. See [Privacy](./privacy).
:::

The cloud adapters are covered by unit tests that use recorded request and response shapes. They have not yet been run against live accounts in the project's own test setup.

## Ollama settings

| Setting | Default | Notes |
| --- | --- | --- |
| `OLLAMA_MODEL` | `llama3:latest` | Any model you have pulled with Ollama |
| `OLLAMA_API_URL` | `http://localhost:11434/api/generate` | Ollama generate endpoint |
| `OLLAMA_NUM_CTX` | `PEERSIGHT_CONTEXT_TOKENS` (8192) | Context window sent to Ollama. Raise it only if your model supports it |
| `OLLAMA_TEMPERATURE` | `0.7` | Invalid values fall back to the default with a warning |
| `OLLAMA_TOP_K` / `OLLAMA_TOP_P` | unset | Passed to Ollama only when set |
| `OLLAMA_TIMEOUT` | `120` | Seconds to wait for one response |

## Cloud settings

| Setting | Default | Notes |
| --- | --- | --- |
| `PEERSIGHT_MODEL` | none | Required for `openai` and `anthropic` unless you pass `--model` |
| `PEERSIGHT_OPENAI_BASE_URL` | `https://api.openai.com/v1` | Point this at any OpenAI-compatible server |
| `PEERSIGHT_ANTHROPIC_BASE_URL` | `https://api.anthropic.com/v1` | |
| `PEERSIGHT_MAX_TOKENS` | `4096` | Maximum output tokens for Anthropic requests |

API keys are read from environment variables. PeerSight never writes them to logs or output files.

## Long papers

A model reads only a fixed context window. PeerSight estimates tokens as about 4 characters each. It reserves room for the review template and the generated review, then works out how many paper characters fit.

- **Short paper:** the whole text goes into one prompt.
- **Long paper:** the text is split at paragraph boundaries into sections that fit. Each section gets a short factual note (one model call per section). The review is then written from the opening section, verbatim, plus those notes.

Long-paper reviews therefore cost more calls and depend on the quality of the notes. The budget comes from `PEERSIGHT_CONTEXT_TOKENS`; set it to the context window of the model you use.
