---
slug: /
sidebar_position: 1
title: Introduction
---

# PeerSight

PeerSight is a command-line tool that gives an academic paper an AI pre-review before you submit it.
It reads a plain-text or PDF paper, asks a local language model (through [Ollama](https://ollama.com)) for a structured review, and prints or saves the result as Markdown text or JSON.

## What it produces

A review with four sections:

- **Summary**
- **Strengths**
- **Weaknesses / Areas for Improvement**
- **Recommendation**: one of Accept, Minor Revision, Major Revision, Reject

## Status

PeerSight 1.0.0 is the first stable release. The public Python API, the command-line options, and the JSON output keys are stable within the 1.x line. Read the [changelog](./changelog) for what changed in each version.
Cloud providers (OpenAI-compatible and Anthropic) and venue profiles ([venues](./venues)) are available. The [Python API](./api) (`peersight.review`) and a local web app (`peersight web`, see [Web app (GUI)](./gui)) are available.

Its output is an automated pre-review. It is not a substitute for expert human review.
