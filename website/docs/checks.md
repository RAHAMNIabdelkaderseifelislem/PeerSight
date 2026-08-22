---
sidebar_position: 7
---

# Review checks

PeerSight v0.7 adds checks that run on the review and the paper text. Read this page to see what each check can and cannot tell you.

## Reviewer panel (`--reviewers`)

With `--reviewers N` (1 to 4), each reviewer gets a different focus added to the same prompt:

| Order | Persona | Focus |
|---|---|---|
| 1 | general | balanced review (always the primary reviewer) |
| 2 | methodology | design, data, baselines, analysis |
| 3 | significance | importance, prior work, support for novelty |
| 4 | clarity | structure, definitions, figures |

Each extra reviewer is one more LLM call on the same paper. With a local model it costs time. With a paid provider it costs money. The JSON output has a `panel` list. The text output has a "Reviewer Panel" section. A reviewer whose output cannot be parsed keeps its raw text.

## Verification pass (always on)

No LLM call is made.

- **Quotes**: text in double quotes (12 characters or more) must appear word for word in the paper, after case and whitespace are normalised. A quote that is not found may be a paraphrase or an extraction error. The report says "not found", not "wrong".
- **Markers**: `[¶n]` citations must point to a paragraph that exists.

## Citation string checks (`--check-citations`)

In-text citations such as `Smith et al., 2019` or `(Jones, 2020)` are matched to the reference list by surname and year. The report lists citations with no matching reference, and references that the text never cites.

This is string matching only. It does not check any database, DOI, or whether the cited work supports the claim.

## Novelty checks (`--check-novelty`, `--related FILE`)

Sentences with phrases such as "to the best of our knowledge", "first", "novel", or "unlike prior work" are listed with their paragraph marker. Every claim is marked **not verified**. PeerSight runs no literature search.

With `--related FILE` (one title per line), the paper title is compared with each related title by word overlap. Titles at 0.6 similarity or higher are reported. This finds close duplicates in a list you provide. It does not find all prior work.

## Limits

- None of these checks confirm that a citation exists, that a result is correct, or that the work is novel.
- The verification pass depends on the text extracted from the paper. Scanned or badly converted files will show more "not found" quotes.
