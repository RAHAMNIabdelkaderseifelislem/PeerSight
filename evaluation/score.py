"""Scores the evaluation results and writes results/metrics.json and results/REPORT.md.

Only papers with a parsed recommendation are scored. Papers without one are
counted as "not scored" and never as wrong. The mapping from recommendation to
decision is set in config.json (default: Accept and Minor Revision count as accept).
"""

import argparse
import csv
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
VALID_RECOMMENDATIONS = ("Accept", "Minor Revision", "Major Revision", "Reject")


def wilson_interval(
    successes: int, n: int, z: float = 1.96
) -> Optional[Tuple[float, float]]:
    """95% Wilson score interval for a proportion. None when n is 0."""
    if n == 0:
        return None
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def recommendation_from_text(review: str) -> Optional[str]:
    """Reads the value under the LAST '## Recommendation' heading.

    Used only when the parser did not produce a recommendation (the model used
    '###' subheaders the parser ignores). Returns None if no valid value is found.
    """
    matches = list(
        re.finditer(
            r"^##\s*Recommendation\s*$", review or "", re.MULTILINE | re.IGNORECASE
        )
    )
    if not matches:
        return None
    tail = review[matches[-1].end() :]
    for line in tail.splitlines():
        candidate = line.strip().strip("*_`#:. ").strip()
        if not candidate:
            continue
        for option in VALID_RECOMMENDATIONS:
            if candidate.lower() == option.lower():
                return option
        return None
    return None


def score(results: List[Dict], positive: List[str]) -> Dict:
    scored = [
        r
        for r in results
        if r.get("ok") and r.get("recommendation") in VALID_RECOMMENDATIONS
    ]
    tp = sum(
        1
        for r in scored
        if r["recommendation"] in positive and r["decision"] == "accept"
    )
    fp = sum(
        1
        for r in scored
        if r["recommendation"] in positive and r["decision"] == "reject"
    )
    fn = sum(
        1
        for r in scored
        if r["recommendation"] not in positive and r["decision"] == "accept"
    )
    tn = sum(
        1
        for r in scored
        if r["recommendation"] not in positive and r["decision"] == "reject"
    )
    n = len(scored)
    correct = tp + tn
    accept_truth = tp + fn
    reject_truth = tn + fp
    recall = tp / accept_truth if accept_truth else None
    specificity = tn / reject_truth if reject_truth else None
    precision = tp / (tp + fp) if (tp + fp) else None
    balanced = (
        (recall + specificity) / 2
        if recall is not None and specificity is not None
        else None
    )
    distribution = {
        v: sum(1 for r in scored if r["recommendation"] == v)
        for v in VALID_RECOMMENDATIONS
    }
    return {
        "papers_in_results": len(results),
        "papers_scored": n,
        "papers_not_scored": len(results) - n,
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "accuracy": correct / n if n else None,
        "accuracy_ci95": wilson_interval(correct, n),
        "balanced_accuracy": balanced,
        "precision_accept": precision,
        "recall_accept": recall,
        "specificity_reject": specificity,
        "baseline_always_reject_accuracy": (reject_truth / n) if n else None,
        "recommendation_distribution": distribution,
        "tokens_total": sum(int(r.get("tokens", 0)) for r in results),
    }


def pct(x: Optional[float]) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def write_report(metrics: Dict, manifest_size: int, cfg: Dict, out_dir: Path) -> None:
    m = metrics
    ci = m["accuracy_ci95"]
    ci_text = "n/a" if ci is None else f"{100 * ci[0]:.1f}% to {100 * ci[1]:.1f}%"
    c = m["confusion"]
    lines = [
        "# PeerSight evaluation report (v0.9)",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"Model: `{cfg['provider']['model']}` via {cfg['provider']['base_url']} (free tier), temperature {cfg['provider']['temperature']}, reviewers {cfg['reviewers']}.",
        f"Dataset: {cfg['dataset']['name']}. {cfg['dataset']['citation']}.",
        f"License: {cfg['dataset']['license_note']}",
        "",
        "## Coverage",
        f"- Papers in the manifest: {manifest_size}",
        f"- Papers with a result file: {m['papers_in_results']}",
        f"- Papers scored (parsed recommendation): {m['papers_scored']}",
        f"- Papers not scored: {m['papers_not_scored']} (counted as neither right nor wrong)",
        f"- Tokens used (reported by the provider): {m['tokens_total']}",
        "",
        "## Results on the scored papers",
        f"- Accuracy: {pct(m['accuracy'])} (95% Wilson interval {ci_text})",
        f"- Balanced accuracy: {pct(m['balanced_accuracy'])}",
        f"- Recall on accepted papers: {pct(m['recall_accept'])}",
        f"- Specificity on rejected papers: {pct(m['specificity_reject'])}",
        f"- Precision of 'accept': {pct(m['precision_accept'])}",
        f"- Baseline, always reject: {pct(m['baseline_always_reject_accuracy'])} accuracy",
        "",
        "Confusion (predicted accept vs. decision):",
        "",
        "| | decision accept | decision reject |",
        "|---|---|---|",
        f"| predicted accept | {c['tp']} | {c['fp']} |",
        f"| predicted reject | {c['fn']} | {c['tn']} |",
        "",
        "Recommendation counts: "
        + ", ".join(f"{k}: {v}" for k, v in m["recommendation_distribution"].items()),
        "",
        "## Limits",
        "- The sample is small and was drawn to be balanced. Accuracy on a balanced sample does not estimate accuracy on real submissions.",
        "- The papers are from ICLR 2017. The model may have seen them in training. No contamination check was run.",
        "- The decision is a venue outcome, not a judgement of quality. A model that matches it has not shown that its reviews are correct.",
        "- Only one review per paper was run. Run-to-run variation was not measured.",
        "- Free-tier limits can cut the run short. Papers not run are reported as missing, not as errors.",
        "- No acceptance rate is claimed in this report. Dataset counts come from the PeerRead data folder (Kang et al., 2018).",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--manifest", type=Path, default=HERE / "manifest.csv")
    parser.add_argument("--config", type=Path, default=HERE / "config.json")
    parser.add_argument("--raw", type=Path, default=HERE / "results" / "raw")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    with open(args.manifest, newline="", encoding="utf-8") as fh:
        manifest = list(csv.DictReader(fh))
    results = []
    source_counts = {"parser": 0, "review_text": 0, "none": 0}
    for row in manifest:
        path = args.raw / f"{row['paper_id']}.json"
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            rec = data.get("recommendation", "")
            source = "parser" if rec in VALID_RECOMMENDATIONS else "none"
            if source == "none":
                from_text = recommendation_from_text(
                    data.get("review") if isinstance(data.get("review"), str) else ""
                )
                if from_text:
                    rec, source = from_text, "review_text"
            source_counts[source] += 1
            entry = {k: v for k, v in data.items() if k != "review"}
            entry["recommendation"] = rec
            entry["recommendation_source"] = source
            results.append(entry)
    metrics = score(results, cfg["positive_recommendations"])
    metrics["recommendation_source_counts"] = source_counts
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )
    write_report(metrics, len(manifest), cfg, args.out)
    report = args.out / "REPORT.md"
    report.write_text(
        report.read_text(encoding="utf-8")
        + "\n## Recommendation source\n"
        + f"- Read by the parser: {source_counts['parser']}\n"
        + f"- Read from the final '## Recommendation' line of the review text (parser missed it): {source_counts['review_text']}\n"
        + f"- No recommendation found: {source_counts['none']}\n",
        encoding="utf-8",
    )
    print(
        f"Scored {metrics['papers_scored']} of {len(manifest)} papers. Accuracy: {pct(metrics['accuracy'])}"
    )


if __name__ == "__main__":
    main()
