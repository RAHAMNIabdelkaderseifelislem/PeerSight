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
| `--model NAME` | Ollama model override |
| `--api-url URL` | Ollama API URL override |
| `-t, --temperature X` | Sampling temperature |
| `--top-k N`, `--top-p X` | Sampling options |
| `--search`, `--search-engine NAME` | Open a browser search for the paper title |
| `--check-references` | Extract references (experimental; not yet checked) |
| `-v`, `-vv` | Progress output, then debug output |
| `--version` | Print the version |

Exit codes: `0` success, `1` generation or output failure, `2` unexpected error.
