"""Reviewer personas for a multi-reviewer panel (v0.7).

Each persona adds a short focus instruction to the normal review prompt. The
first persona is the primary reviewer. With `reviewers=1` (the default) the
output is the same as before v0.7.

Each extra reviewer is one more LLM call on the same paper, so a panel takes
longer, and it costs money when a paid provider is used.
"""

from typing import Dict, List, Tuple

PERSONAS: Dict[str, str] = {
    "general": (
        "Review the paper as a careful, balanced reviewer covering all aspects."
    ),
    "methodology": (
        "Focus on the methodology: study design, data, baselines, statistical "
        "analysis, reproducibility, and whether the conclusions follow from the evidence."
    ),
    "significance": (
        "Focus on significance and contribution: the problem's importance, how the "
        "work relates to prior work, and whether the claimed novelty is supported."
    ),
    "clarity": (
        "Focus on clarity and presentation: structure, definitions, notation, "
        "figures and tables, and whether a reader in the field can follow the paper."
    ),
}

# Order matters: the first entry is the primary reviewer.
PANEL_ORDER: Tuple[str, ...] = ("general", "methodology", "significance", "clarity")
MAX_REVIEWERS = len(PANEL_ORDER)


def panel_names(count: int) -> List[str]:
    """Returns the persona names for a panel of `count` reviewers."""
    if not isinstance(count, int) or isinstance(count, bool):
        raise ValueError("reviewers must be an integer")
    if count < 1 or count > MAX_REVIEWERS:
        raise ValueError(f"reviewers must be between 1 and {MAX_REVIEWERS}")
    return list(PANEL_ORDER[:count])


def focus_block(name: str) -> str:
    """Returns the prompt text for one persona. Empty for the default reviewer."""
    if name == "general":
        return ""
    if name not in PERSONAS:
        raise ValueError(f"unknown reviewer persona: {name}")
    return f"**Reviewer focus ({name}):** {PERSONAS[name]}"
