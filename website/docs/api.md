---
sidebar_position: 7
---

# Python API

Available from v0.5. The public names are `peersight.review` and `peersight.ReviewError`. Anything under `peersight.core` or other internal modules may change.

## Stability (from 1.0.0)

- `peersight.review`, its keyword arguments, its return keys, and `peersight.ReviewError` are stable within the 1.x line. A breaking change needs a new major version.
- Adding an optional keyword argument or a new return key is not breaking.
- The command-line options and the JSON output keys follow the same rule.
- Modules other than `peersight.api`, such as `peersight.core`, are internal and may change in any release.

```python
import peersight

result = peersight.review(
    "paper.txt",
    provider="ollama",        # or "openai", "anthropic"
    model=None,               # None uses the configured model
    venue_file=None,          # optional venue profile path
    check_references=False,
)

if result["parsed"]:
    print(result["recommendation"])
    print(result["summary"])
else:
    print(result["text"])     # model output that did not match the expected sections
```

## `review(paper_path, *, provider=None, model=None, temperature=None, venue_file=None, check_references=False, reviewers=1, check_citations=False, check_novelty=False)`

Returns a dict.

| Key | When present | Value |
| --- | --- | --- |
| `parsed` | always | `True` when all sections were found, otherwise `False` |
| `summary`, `strengths`, `weaknesses`, `recommendation` | `parsed` is `True` | Section text |
| `reference_checks` | `check_references=True` and `parsed` is `True` | One entry per reference: `reference`, `ok`, `issues` |
| `text` | `parsed` is `False` | The cleaned model output |

Raises `peersight.ReviewError` when the review cannot be generated. The reason is written to the log, not to the exception message.

## Providers and keys

Keys are read from the environment, the same as the CLI. Nothing is passed as an argument. See [Providers](./providers).

## Limits

- `review()` reads a file path. Pass the text in a file.
- It makes the same model calls as the CLI. With a cloud provider, the paper is sent to that provider. See [Privacy](./privacy).
