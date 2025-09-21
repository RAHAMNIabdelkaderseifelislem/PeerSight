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

PeerSight is an early-stage project (version 0.3.0). Read the [changelog](./changelog) for what works today.
Cloud providers (OpenAI-compatible and Anthropic) are available. Features listed under [venues](./venues) and [API](./api) are planned, not available yet.

Its output is an automated pre-review. It is not a substitute for expert human review.
