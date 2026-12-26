"""Builds the evaluation manifest from a local PeerRead checkout.

Usage:
    python evaluation/make_sample.py --peerread ~/.cache/PeerRead

The sample is stratified: `per_class` accepted and `per_class` rejected papers,
drawn with a fixed seed from every paper that has a PDF. The manifest holds
paper ids, titles, and labels only. It does not contain PDFs.
"""

import argparse
import csv
import json
import random
from pathlib import Path
from typing import Dict, List

HERE = Path(__file__).resolve().parent


def collect(peerread_root: Path) -> List[Dict]:
    """Returns one record per paper that has both a review JSON and a PDF."""
    base = peerread_root / "data" / "iclr_2017"
    records: List[Dict] = []
    for split in ("train", "dev", "test"):
        for review_file in sorted((base / split / "reviews").glob("*.json")):
            paper_id = review_file.stem
            pdf = base / split / "pdfs" / f"{paper_id}.pdf"
            if not pdf.exists():
                continue
            data = json.loads(review_file.read_text(encoding="utf-8"))
            if not isinstance(data.get("accepted"), bool):
                continue
            records.append(
                {
                    "paper_id": f"iclr2017-{paper_id}",
                    "split": split,
                    "decision": "accept" if data["accepted"] else "reject",
                    "title": " ".join(str(data.get("title", "")).split()),
                    "pdf": str(pdf.relative_to(peerread_root)),
                }
            )
    ids = [r["paper_id"] for r in records]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate paper ids in PeerRead data")
    return records


def stratified_sample(records: List[Dict], per_class: int, seed: int) -> List[Dict]:
    rng = random.Random(seed)
    chosen: List[Dict] = []
    for label in ("accept", "reject"):
        pool = sorted(
            (r for r in records if r["decision"] == label), key=lambda r: r["paper_id"]
        )
        if len(pool) < per_class:
            raise ValueError(
                f"only {len(pool)} '{label}' papers available, need {per_class}"
            )
        chosen += rng.sample(pool, per_class)
    return sorted(chosen, key=lambda r: r["paper_id"])


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--peerread", required=True, type=Path, help="Path to a PeerRead checkout"
    )
    parser.add_argument("--config", type=Path, default=HERE / "config.json")
    parser.add_argument("--out", type=Path, default=HERE / "manifest.csv")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    records = collect(args.peerread.expanduser())
    sample = stratified_sample(
        records, config["sample"]["per_class"], config["sample"]["seed"]
    )
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["paper_id", "split", "decision", "title", "pdf"]
        )
        writer.writeheader()
        writer.writerows(sample)
    print(
        f"Wrote {len(sample)} papers to {args.out} (pool: {len(records)} papers with PDFs)"
    )


if __name__ == "__main__":
    main()
