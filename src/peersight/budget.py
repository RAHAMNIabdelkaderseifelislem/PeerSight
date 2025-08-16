"""
Rough token budgeting for prompts.

Token counts are estimated from characters (about 4 characters per token for
English text). This is an estimate, not a tokenizer. It is used to decide how
much paper text fits in one prompt before the paper is split into chunks.
"""

CHARS_PER_TOKEN = 4
# Space reserved for the review template and instructions
PROMPT_OVERHEAD_TOKENS = 1500
# Space reserved for the generated review
OUTPUT_RESERVE_TOKENS = 1500
# Never give the paper less than this many tokens, even with a tiny context
MIN_PAPER_TOKENS = 512


def estimate_tokens(text: str) -> int:
    """Returns an estimated token count for text."""
    if not text:
        return 0
    return (len(text) + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN


def paper_char_budget(context_tokens: int) -> int:
    """
    Returns how many paper characters fit in one prompt for a model whose
    context window is context_tokens, leaving room for the template and output.
    """
    usable = context_tokens - PROMPT_OVERHEAD_TOKENS - OUTPUT_RESERVE_TOKENS
    return max(usable, MIN_PAPER_TOKENS) * CHARS_PER_TOKEN
