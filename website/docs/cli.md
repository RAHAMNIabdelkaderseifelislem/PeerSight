---
sidebar_position: 6
---

# CLI

```text
peersight PAPER [options]
```

| Option | Purpose |
| --- | --- |
| `PAPER` | Path to a `.txt` or `.pdf` file |
| `-o, --output FILE` | Save the review to FILE instead of printing it |
| `--json` | Output JSON instead of text |
| `--provider NAME` | `ollama` (default), `openai` or `anthropic`. See [Providers](./providers) |
| `--model NAME` | Model name (Ollama tag, or the cloud model for `openai` and `anthropic`) |
| `--api-url URL` | Ollama API URL override (Ollama only) |
| `-t, --temperature X` | Sampling temperature |
| `--top-k N`, `--top-p X` | Sampling options |
| `--search`, `--search-engine NAME` | Open a browser search for the paper title |
| `--check-references` | Extract references and check their structure (year, author, DOI). Does not verify that works exist |
| `--venue-file PATH` | Add a venue profile's requirements to the review. See [Venues](./venues) |
| `-v`, `-vv` | Progress output, then debug output |
| `--version` | Print the version |

Papers longer than one prompt are condensed section by section first. See [Long papers](./providers#long-papers).

Exit codes: `0` success, `1` generation or output failure, `2` unexpected error.
