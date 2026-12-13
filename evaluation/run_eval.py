"""Resumable evaluation runner.

It reviews each paper in the manifest and stores one JSON file per paper in
results/raw/ (not committed). Re-running skips papers that already have a result.

Providers: the primary provider in config.json is used first. If it still
returns HTTP 429 after PeerSight's own retries, the paper is retried with the
next fallback in config.json whose API key is set in the environment. A paper
that fails only because every provider was rate-limited is NOT recorded, so it
stays pending for a later run.

Daily limits are tracked per provider in results/usage.json (UTC day). A
provider is skipped once its token budget or paper cap for the day is used up.

Usage:
    GROQ_API_KEY=... [OPENROUTER_API_KEY=...] python evaluation/run_eval.py [--max-papers N] [--dry-run]

API keys are read from the environment only. They are never written to a file.
"""

import argparse
import csv
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "results" / "raw"
USAGE_FILE = HERE / "results" / "usage.json"


class RateLimitWatch(logging.Handler):
    """Sets .hit when a log message reports HTTP 429."""

    def __init__(self) -> None:
        super().__init__()
        self.hit = False

    def emit(self, record: logging.LogRecord) -> None:
        if "429" in record.getMessage():
            self.hit = True


def license_block(cfg: dict) -> str:
    """Returns '' if the data license permits sending papers to third-party APIs, else the reason."""
    lic = cfg.get("data_license", {})
    if lic.get("third_party_llm_permitted") is not True:
        return (
            "Blocked: the data license does not permit sending these papers to third-party APIs "
            f"({lic.get('license_found', 'no license recorded')}). Set data_license.third_party_llm_permitted "
            "to true in config.json only with written permission or a license that allows this, and record it."
        )
    if not str(lic.get("permission_evidence", "")).strip():
        return "Blocked: data_license.permission_evidence is empty. Record the permission or license first."
    return ""


def configure_environment(primary: dict) -> None:
    """Sets PeerSight settings before peersight is imported (config reads env at import)."""
    key = os.environ.get(primary["api_key_env"])
    if not key:
        sys.exit(f"Set {primary['api_key_env']} in the environment (not in a file).")
    os.environ["PEERSIGHT_PROVIDER"] = primary["name"]
    os.environ["PEERSIGHT_OPENAI_BASE_URL"] = primary["base_url"]
    os.environ["PEERSIGHT_API_KEY"] = key
    os.environ["PEERSIGHT_MODEL"] = primary["model"]
    os.environ["PEERSIGHT_MAX_TOKENS"] = str(primary["max_output_tokens"])
    os.environ["PEERSIGHT_TPM_LIMIT"] = str(primary["tpm_limit"])


def activate(config_module, entry: dict) -> None:
    """Points PeerSight at one provider entry for the next call."""
    config_module.OPENAI_BASE_URL = entry["base_url"]
    config_module.API_KEY = os.environ[entry["api_key_env"]]
    config_module.PEERSIGHT_MAX_TOKENS = int(entry["max_output_tokens"])
    config_module.PEERSIGHT_TPM_LIMIT = int(entry["tpm_limit"])


def load_usage() -> dict:
    """Returns {day: {provider_label: {"tokens", "papers"}}}. Migrates the older flat format to 'groq'."""
    if not USAGE_FILE.exists():
        return {}
    usage = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
    for day, info in usage.items():
        if "providers" not in info:
            usage[day] = {
                "providers": {
                    "groq": {
                        "tokens": info.get("tokens", 0),
                        "papers": info.get("papers", 0),
                    }
                }
            }
    return usage


def save_usage(usage: dict) -> None:
    USAGE_FILE.write_text(json.dumps(usage, indent=2) + "\n", encoding="utf-8")


def today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def provider_spent(usage: dict, day: str, label: str) -> dict:
    return (
        usage.get(day, {}).get("providers", {}).get(label, {"tokens": 0, "papers": 0})
    )


def is_exhausted(entry: dict, usage: dict, day: str, margin: int) -> bool:
    spent = provider_spent(usage, day, entry["label"])
    budget = entry.get("daily_token_budget", 0)
    cap = entry.get("daily_paper_cap", 0)
    if budget and spent["tokens"] >= budget - margin:
        return True
    if cap and spent["papers"] >= cap:
        return True
    return False


def record_usage(
    usage: dict, day: str, label: str, tokens: int, paper_done: bool
) -> None:
    """Tokens count for every attempt. A paper counts only when its result is recorded."""
    day_info = usage.setdefault(day, {"providers": {}})
    slot = day_info["providers"].setdefault(label, {"tokens": 0, "papers": 0})
    slot["tokens"] += tokens
    if paper_done:
        slot["papers"] += 1


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--peerread", type=Path, default=Path("~/.cache/PeerRead").expanduser()
    )
    parser.add_argument("--manifest", type=Path, default=HERE / "manifest.csv")
    parser.add_argument("--config", type=Path, default=HERE / "config.json")
    parser.add_argument(
        "--max-papers", type=int, default=None, help="Stop after this many new papers"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="List what would run; call no API"
    )
    parser.add_argument(
        "--ids",
        default="",
        help="Comma-separated paper ids to run instead of manifest order",
    )
    parser.add_argument(
        "--check-gate",
        action="store_true",
        help="Only check the data-license gate; call no API",
    )
    args = parser.parse_args()

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    blocked = license_block(cfg)
    if args.check_gate:
        print(blocked or "License gate open.")
        sys.exit(2 if blocked else 0)
    if blocked and not args.dry_run:
        sys.exit(blocked)  # refuse before any API call
    if blocked:
        print(blocked)
    with open(args.manifest, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    RAW.mkdir(parents=True, exist_ok=True)
    pending = [r for r in rows if not (RAW / f"{r['paper_id']}.json").exists()]
    done_count = len(rows) - len(pending)
    print(f"{len(rows)} papers in manifest, {done_count} done, {len(pending)} pending.")
    if args.ids:
        wanted = [x.strip() for x in args.ids.split(",") if x.strip()]
        pending = [r for r in pending if r["paper_id"] in wanted]
        pending.sort(key=lambda r: wanted.index(r["paper_id"]))
        print(f"Running {len(pending)} selected papers from --ids.")

    primary = cfg["provider"]
    # Fallbacks are used only when their key is set in the environment.
    chain = [primary] + [
        fb for fb in cfg.get("fallbacks", []) if os.environ.get(fb["api_key_env"])
    ]
    skipped = [
        fb["label"]
        for fb in cfg.get("fallbacks", [])
        if not os.environ.get(fb["api_key_env"])
    ]
    print("Provider order: " + " -> ".join(e["label"] for e in chain))
    if skipped:
        print("No key set, not used: " + ", ".join(skipped))

    if args.dry_run:
        for r in pending[: args.max_papers or len(pending)]:
            print(f"  would review {r['paper_id']} ({r['decision']})")
        return
    if not pending:
        print("Nothing to do.")
        return

    configure_environment(primary)
    sys.path.insert(0, str(HERE.parent / "src"))
    from peersight import config as ps_config
    from peersight import core, providers  # imported after the environment is set

    watch = RateLimitWatch()
    logging.getLogger().addHandler(watch)
    logging.getLogger("peersight").addHandler(watch)

    usage = load_usage()
    margin = cfg["daily_token_margin"]
    done_now = 0
    for row in pending:
        if args.max_papers is not None and done_now >= args.max_papers:
            break
        day = today_utc()
        pdf = args.peerread / row["pdf"]
        attempts = []
        outcome = None
        for entry in chain:
            if is_exhausted(entry, usage, day, margin):
                continue
            activate(ps_config, entry)
            watch.hit = False
            before = providers.USAGE_TOTALS["total"]
            started = time.monotonic()
            error = ""
            try:
                ok, data = core.generate_review(
                    paper_path=str(pdf),
                    reviewers=cfg["reviewers"],
                    review_language=cfg["review_language"],
                    temperature_override=entry["temperature"],
                    provider_override=entry["name"],
                    model_override=entry["model"],
                )
            except (
                Exception
            ) as e:  # record and continue; one paper must not stop the run
                ok, data, error = False, None, f"{type(e).__name__}: {e}"[:300]
            tokens = providers.USAGE_TOTALS["total"] - before
            if not ok and watch.hit:
                record_usage(usage, day, entry["label"], tokens, paper_done=False)
                save_usage(usage)
                attempts.append(entry["label"] + " (429)")
                print(
                    f"{row['paper_id']}: {entry['label']} still rate-limited; trying next provider."
                )
                continue
            record_usage(usage, day, entry["label"], tokens, paper_done=True)
            save_usage(usage)
            outcome = (
                entry,
                ok,
                data,
                error,
                tokens,
                round(time.monotonic() - started, 1),
            )
            break

        if outcome is None:
            print(
                f"All providers rate-limited or used up for {day}. Stopping; re-run later (this paper stays pending)."
            )
            break

        entry, ok, data, error, tokens, seconds = outcome
        attempts.append(entry["label"])
        recommendation = (
            data.get("recommendation", "") if isinstance(data, dict) else ""
        )
        result = {
            "paper_id": row["paper_id"],
            "split": row["split"],
            "decision": row["decision"],
            "ok": bool(ok and data is not None),
            "parsed": isinstance(data, dict),
            "recommendation": recommendation,
            "tokens": tokens,
            "seconds": seconds,
            "error": error,
            "provider": entry["label"],
            "attempts": attempts,
            "run_date_utc": day,
            "review": data,
        }
        (RAW / f"{row['paper_id']}.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        done_now += 1
        print(
            f"{row['paper_id']}: {recommendation or 'no parsed result'} via {entry['label']} ({tokens} tokens) {error}"
        )
    print(f"Finished this run: {done_now} papers.")


if __name__ == "__main__":
    main()
