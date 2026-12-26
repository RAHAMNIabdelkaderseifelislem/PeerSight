"""Input conversion for DOCX and LaTeX papers (v0.6).

DOCX uses `python-docx`, which is a core dependency since v0.6.0.
LaTeX is converted with a small regex pass. It does not expand macros or follow
\\input, and it is not a LaTeX parser. Check the result for odd text.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

try:
    import docx  # python-docx

    DOCX_AVAILABLE = True
except ImportError:
    docx = None  # type: ignore[assignment]
    DOCX_AVAILABLE = False


def docx_to_text(path: str) -> Optional[str]:
    """Extracts paragraphs from a .docx file. Headings become '## ' or '### ' lines."""
    if not DOCX_AVAILABLE:
        logger.error(
            "DOCX input needs the 'python-docx' package. Reinstall peersight or run: pip install \"python-docx>=1.1\""
        )
        return None
    document = docx.Document(path)
    lines = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style = (paragraph.style.name or "") if paragraph.style is not None else ""
        if style.startswith("Heading 1") or style == "Title":
            lines.append(f"## {text}")
        elif style.startswith("Heading"):
            lines.append(f"### {text}")
        else:
            lines.append(text)
    return "\n\n".join(lines)


_COMMENT_RE = re.compile(r"(?<!\\)%.*$", re.MULTILINE)
_SECTION_RE = re.compile(r"\\section\*?\{([^}]*)\}")
_SUBSECTION_RE = re.compile(r"\\subsection\*?\{([^}]*)\}")
_CITE_RE = re.compile(r"\\cite[a-zA-Z]*\{([^}]*)\}")
_DROP_RE = re.compile(
    r"\\(?:label|ref|eqref|pageref|maketitle|centering|noindent|newpage)(?:\{[^}]*\})?"
)
_BEGIN_END_RE = re.compile(
    r"\\(?:begin|end)\{(?:document|abstract|itemize|enumerate|figure|table|equation|align)\*?\}"
)
_INLINE_RE = re.compile(r"\\(?:textbf|textit|emph|texttt|textsc)\{([^}]*)\}")
_TITLE_RE = re.compile(r"\\title\{([^}]*)\}")


def latex_to_text(source: str) -> str:
    """Converts LaTeX source to plain text that keeps section headings."""
    text = _COMMENT_RE.sub("", source)
    text = _TITLE_RE.sub(lambda m: f"## {m.group(1).strip()}\n\n", text)
    text = _SECTION_RE.sub(lambda m: f"\n\n## {m.group(1).strip()}\n\n", text)
    text = _SUBSECTION_RE.sub(lambda m: f"\n\n### {m.group(1).strip()}\n\n", text)
    text = _CITE_RE.sub(lambda m: f"[{m.group(1).strip()}]", text)
    text = _INLINE_RE.sub(lambda m: m.group(1), text)
    text = _DROP_RE.sub("", text)
    text = _BEGIN_END_RE.sub("", text)
    text = text.replace("~", " ").replace("\\\\", "\n")
    text = text.replace("\\%", "%").replace("\\&", "&").replace("\\_", "_")
    text = re.sub(r"\\[a-zA-Z]+\*?", "", text)  # drop remaining bare commands
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def latex_file_to_text(path: str) -> Optional[str]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return latex_to_text(handle.read())
    except (OSError, UnicodeDecodeError) as e:
        logger.error(f"Could not read LaTeX file '{path}': {e}")
        return None
