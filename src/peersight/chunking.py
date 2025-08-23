"""Splits long paper text into prompt-sized chunks without losing content."""

import re
from typing import List


def _hard_split(text: str, max_chars: int) -> List[str]:
    """Splits one oversized paragraph at spaces where possible."""
    pieces: List[str] = []
    while len(text) > max_chars:
        cut = text.rfind(" ", 0, max_chars)
        if cut <= 0:
            cut = max_chars
        pieces.append(text[:cut].strip())
        text = text[cut:].strip()
    if text:
        pieces.append(text)
    return pieces


def split_into_chunks(text: str, max_chars: int) -> List[str]:
    """
    Splits text into chunks of at most max_chars characters.
    Paragraphs (separated by blank lines) are kept together when they fit;
    oversized paragraphs are split at word boundaries.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    chunks: List[str] = []
    current = ""
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        pieces = (
            _hard_split(paragraph, max_chars)
            if len(paragraph) > max_chars
            else [paragraph]
        )
        for piece in pieces:
            candidate = piece if not current else f"{current}\n\n{piece}"
            if len(candidate) <= max_chars:
                current = candidate
            else:
                chunks.append(current)
                current = piece
    if current:
        chunks.append(current)
    return chunks
