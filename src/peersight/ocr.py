"""OCR for scanned PDFs (v0.6). Optional.

Needs the 'ocr' extra (`pip install "peersight[ocr]"`) and the Tesseract program
on PATH. Languages come from PEERSIGHT_OCR_LANG (default "eng"; for Arabic and
French use "eng+fra+ara" if those language packs are installed).

If anything is missing, ocr_available() says what is missing, and the caller
reports the scanned PDF as an error instead of returning empty text.
"""

import logging
import os
import shutil
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


def ocr_available() -> Tuple[bool, str]:
    """Returns (True, "") when OCR can run, otherwise (False, reason)."""
    missing = []
    try:
        import pypdfium2  # noqa: F401
    except ImportError:
        missing.append('pypdfium2 (pip install "peersight[ocr]")')
    try:
        import pytesseract  # noqa: F401
    except ImportError:
        missing.append('pytesseract (pip install "peersight[ocr]")')
    if shutil.which("tesseract") is None:
        missing.append(
            "the Tesseract program (install it and make sure 'tesseract' is on PATH)"
        )
    if missing:
        return False, "; ".join(missing)
    return True, ""


def ocr_pdf(file_path: str) -> Optional[str]:
    """Runs OCR on every page of a PDF. Returns the text, or None on failure."""
    ok, reason = ocr_available()
    if not ok:
        logger.error(f"OCR is not available: {reason}")
        return None
    import pypdfium2
    import pytesseract

    languages = os.getenv("PEERSIGHT_OCR_LANG", "eng").strip() or "eng"
    try:
        pdf = pypdfium2.PdfDocument(file_path)
        parts = []
        for index in range(len(pdf)):
            image = pdf[index].render(scale=2).to_pil()
            parts.append(pytesseract.image_to_string(image, lang=languages))
        text = "\n\n".join(p.strip() for p in parts if p and p.strip())
    except Exception as e:  # OCR engine errors (for example, a missing language pack)
        logger.error(f"OCR failed for '{file_path}' (languages '{languages}'): {e}")
        return None
    logger.info(f"OCR produced {len(text)} characters from '{file_path}'.")
    return text
