"""Batch review of a folder of papers (v0.8).

Each supported file in the folder (not subfolders) is reviewed in sorted order.
A failure on one paper is recorded and the batch continues. The output folder
gets one review per paper and a `summary.csv`.
"""

import csv
import json
import logging
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

SUPPORTED_SUFFIXES = (".txt", ".pdf", ".docx", ".tex", ".latex")
SUMMARY_FIELDS = ["file", "status", "recommendation", "output", "error"]


def list_papers(input_dir: str) -> List[Path]:
    """Returns supported paper files directly inside `input_dir`, sorted by name."""
    folder = Path(input_dir)
    if not folder.is_dir():
        raise ValueError(f"not a folder: {input_dir}")
    return sorted(
        p
        for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES
    )


def _render(data: Any, as_json: bool) -> str:
    if as_json:
        return json.dumps(data, indent=4, ensure_ascii=False)
    if isinstance(data, dict):
        from . import main as cli  # imported here to avoid a circular import

        return cli.format_review_dict_to_text(data)
    return str(data)


def run_batch(
    input_dir: str,
    output_dir: str,
    *,
    as_json: bool = False,
    review_fn: Callable[..., Any],
    review_kwargs: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, str]]:
    """Reviews every paper in `input_dir`. Returns one summary row per paper."""
    from . import utils

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    kwargs = dict(review_kwargs or {})
    rows: List[Dict[str, str]] = []
    for paper in list_papers(input_dir):
        row = {
            "file": paper.name,
            "status": "failed",
            "recommendation": "",
            "output": "",
            "error": "",
        }
        try:
            ok, data = review_fn(paper_path=str(paper), **kwargs)
        except Exception as e:  # keep going: one bad paper must not stop the batch
            logger.error(f"Review of {paper.name} raised an error: {e}")
            ok, data = False, None
            row["error"] = str(e)[:200]
        if ok and data is not None:
            ext = "json" if as_json else "txt"
            target = out / f"{paper.name}.review.{ext}"
            if utils.write_text_file(str(target), _render(data, as_json)):
                row["status"] = "ok"
                row["output"] = target.name
                if isinstance(data, dict):
                    row["recommendation"] = str(data.get("recommendation", ""))
            else:
                row["error"] = "could not write output"
        elif not row["error"]:
            row["error"] = "review failed; see the log"
        rows.append(row)
        logger.info(f"Batch: {paper.name}: {row['status']}")

    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return rows
