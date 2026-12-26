---
sidebar_position: 6
---

# CLI

```text
peersight PAPER [options]
peersight config            # show effective settings (keys shown as set / not set)
peersight web [--host H] [--port P]   # local web app, default 127.0.0.1:8765
```

| Option | Purpose |
| --- | --- |
| `PAPER` | Path to a `.txt`, `.pdf`, `.docx`, or `.tex` file |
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
| `--review-language CODE` | `auto` (default), `en`, `fr`, or `ar`. Sets the language of the review body; headers stay in English |
| `-q, --quiet` | Show only errors on stderr |
| `-v`, `-vv` | Progress output, then debug output |
| `--version` | Print the version |

Papers longer than one prompt are condensed section by section first. See [Long papers](./providers#long-papers).

## Review checks (v0.7)

| Flag | What it does |
|---|---|
| `--reviewers N` | Run a panel of N reviewers (1 to 4). Each extra reviewer is one more LLM call. |
| `--check-citations` | Match in-text citations to the reference list by surname and year (string match only). |
| `--check-novelty` | List sentences that claim novelty. They stay "not verified". |
| `--related FILE` | Compare the title with related-work titles (one per line). Implies `--check-novelty`. |

The verification pass runs on every review and needs no flag.

## Revision workflow (v0.8)

| Command or flag | What it does |
|---|---|
| `--plan-out plan.json` | Save a revision plan: one item per weakness (W1, W2, ...). |
| `--previous-plan plan.json` | Re-review a revised paper with the earlier comments as context. |
| `peersight letter plan.json [-o letter.md] [--title T]` | Build a response-to-reviewers draft. |
| `peersight batch DIR --out-dir OUT [--json] [--reviewers N] [--venue-file F]` | Review every supported paper in DIR (not subfolders). Writes `summary.csv`. |

## Local web UI

`peersight web` starts the local web app on `http://127.0.0.1:8765/`. Upload a paper or paste its text, add a venue profile, choose a provider, reviewers and extra checks, then read the results, the verification report, and the revision plan. See [Web app (GUI)](./gui) for the screens, what is stored, and the security model.

Exit codes: `0` success, `1` generation or output failure, `2` unexpected error.
