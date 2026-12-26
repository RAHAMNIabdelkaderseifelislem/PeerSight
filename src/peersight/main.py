"""
PeerSight: AI Academic Paper Reviewer Command-Line Interface.
Handles argument parsing and invokes the core review generation logic.
"""

import argparse
import json
import logging
import sys
from typing import Any, Dict, Optional, Union  # Added Any

from . import __version__, config, core, prompts, providers, revision, utils, web

# Define logger at module level, configure it in setup_logging
logger = logging.getLogger(__name__)


def setup_logging(level=logging.WARNING):
    """Configures root logger."""
    root_logger = logging.getLogger()
    if root_logger.hasHandlers():
        root_logger.handlers.clear()  # Moved clear to own line

    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stderr)],
    )
    global logger
    logger = logging.getLogger(__name__)  # Separate line
    logger.debug("Root logger configured.")  # Separate line


def setup_arg_parser():
    parser = argparse.ArgumentParser(
        description="PeerSight: AI Academic Paper Reviewer"
    )
    parser.add_argument(
        "paper_path", help="Path to the academic paper plain text file."
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Path to save the generated review. Output format depends on --json flag.",
    )
    parser.add_argument(
        "--provider",
        choices=sorted(providers.PROVIDERS),
        default=None,
        help=f"LLM provider (default: {config.LLM_PROVIDER}). 'openai' needs PEERSIGHT_API_KEY and --model.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output the review in JSON format instead of plain text.",
    )
    parser.add_argument(
        "--model", help=f"Override the Ollama model (default: {config.OLLAMA_MODEL})"
    )
    parser.add_argument(
        "--api-url",
        help=f"Override the Ollama API URL (default: {config.OLLAMA_API_URL})",
    )
    parser.add_argument(
        "-t",
        "--temperature",
        type=float,
        default=None,
        help=f"Set LLM temperature (default: {config.OLLAMA_TEMPERATURE})",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Set LLM top-k sampling (e.g., 40; default: Ollama internal)",
    )
    parser.add_argument(
        "--top-p",
        type=float,
        default=None,
        help="Set LLM top-p nucleus sampling (e.g., 0.9; default: Ollama internal)",
    )
    # --- Add Web Search Flags ---
    search_engines = ["google_scholar", "pubmed", "semantic_scholar", "arxiv", "google"]
    parser.add_argument(
        "--search",
        action="store_true",
        help="Perform a web search for the paper title (opens browser).",
    )
    parser.add_argument(
        "--search-engine",
        choices=search_engines,
        default="google_scholar",
        help=f"Search engine to use with --search (default: google_scholar). Choices: {', '.join(search_engines)}",
    )
    parser.add_argument(
        "--check-references",
        action="store_true",
        help="Extract references and check their structure (year, author, DOI). Does not verify that works exist.",
    )
    parser.add_argument(
        "--review-language",
        default="auto",
        choices=["auto", "en", "fr", "ar"],
        help="Language for the review body text (default: detect from the paper). Section headers stay in English.",
    )
    parser.add_argument(
        "--reviewers",
        type=int,
        choices=[1, 2, 3, 4],
        default=1,
        help="Number of reviewers in the panel, each with a different focus (default: 1). Each extra reviewer is one more LLM call.",
    )
    parser.add_argument(
        "--check-citations",
        action="store_true",
        help="Match in-text citations with the reference list by surname and year (string match only).",
    )
    parser.add_argument(
        "--check-novelty",
        action="store_true",
        help="List sentences that claim novelty. Claims are marked not verified.",
    )
    parser.add_argument(
        "--related",
        metavar="FILE",
        help="File with related-work titles, one per line. Implies --check-novelty and reports title overlap.",
    )
    parser.add_argument(
        "--plan-out",
        metavar="FILE",
        help="Save a revision plan (JSON) built from the weaknesses. Edit it, then pass it to --previous-plan in a later round.",
    )
    parser.add_argument(
        "--previous-plan",
        metavar="FILE",
        help="Re-review a revised paper using the revision plan saved from an earlier round (see --plan-out).",
    )
    parser.add_argument(
        "--venue-file",
        default=None,
        metavar="PATH",
        help="Path to a venue profile (Name:, Page limit:, Anonymous:, ... lines). Adds venue requirements to the review.",
    )
    parser.add_argument(
        "--agent-loop",
        action="store_true",
        help="Check each weakness against the paper with bounded tool use (off by default). "
        "Limits: 4 steps per weakness, 20000 estimated tokens per run.",
    )
    parser.add_argument(
        "--literature",
        choices=["arxiv", "semantic_scholar"],
        default=None,
        help="With --agent-loop: also search this literature service. Search queries are "
        "built from the review's weaknesses and sent over the network. Off by default.",
    )
    parser.add_argument(
        "--trace-out",
        metavar="PATH",
        default=None,
        help="Write a JSON-lines trace of model and tool calls (latency, tokens, status; "
        "no paper or review text) to PATH.",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Show only errors on stderr (overrides -v).",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="Increase output verbosity (-v for progress, -vv for debug; default shows warnings only)",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def set_logging_level(verbosity_level):
    # Default: warnings and errors only. -v shows progress, -vv shows debug detail.
    if verbosity_level >= 2:
        level = logging.DEBUG
    elif verbosity_level == 1:
        level = logging.INFO
    else:
        level = logging.WARNING
    current_level_name = logging.getLevelName(logging.getLogger().getEffectiveLevel())
    new_level_name = logging.getLevelName(level)
    if current_level_name != new_level_name:
        logging.getLogger().setLevel(level)
        logger.log(level, f"Effective logging level set to: {new_level_name}")


def _panel_entry_text(entry: Dict[str, Any]) -> str:
    """Formats one reviewer of a panel for the text output (v0.7)."""
    head = f"### Reviewer: {entry.get('persona', 'unknown')}"
    if not entry.get("parsed", False):
        return head + "\n(output could not be parsed)\n" + entry.get("text", "")
    return (
        head
        + f"\nRecommendation: {entry.get('recommendation', '')}"
        + f"\nStrengths: {entry.get('strengths', '')}"
        + f"\nWeaknesses: {entry.get('weaknesses', '')}"
    )


def format_review_dict_to_text(review_dict: Dict[str, Any]) -> str:
    """Formats the parsed review dictionary back into text."""
    # ... (Keep this helper function as is) ...
    parts = [
        prompts.REVIEW_SECTION_SUMMARY,
        review_dict.get("summary", ""),
        prompts.REVIEW_SECTION_STRENGTHS,
        review_dict.get("strengths", ""),
        prompts.REVIEW_SECTION_WEAKNESSES,
        review_dict.get("weaknesses", ""),
        prompts.REVIEW_SECTION_RECOMMENDATION,
        review_dict.get("recommendation", ""),
    ]
    text = "\n\n".join(p.strip() for p in parts if p is not None)
    panel = review_dict.get("panel")
    if panel:
        text += "\n\n## Reviewer Panel\n" + "\n\n".join(
            _panel_entry_text(e) for e in panel
        )
    report = review_dict.get("format_report")
    if report is not None:
        score = report.get("score")
        score_text = (
            "not scored"
            if score is None
            else f"{round(score * 100)}% of decided checks passed"
        )
        lines = [
            f"- {c['name']}: {c['status']} ({c['detail']})"
            for c in report.get("checks", [])
        ]
        text += "\n\n## Venue Format Checks\n" + score_text + "\n" + "\n".join(lines)
    rr = review_dict.get("re_review")
    if rr is not None:
        changed = "changed" if rr.get("recommendation_changed") else "unchanged"
        text += (
            "\n\n## Re-review\n"
            + f"Previous recommendation: {rr.get('previous_recommendation') or 'none'}. "
            + f"New recommendation: {rr.get('new_recommendation') or 'none'} ({changed}). "
            + f"{rr.get('note', '')}"
        )
    verif = review_dict.get("verification")
    if verif is not None:
        lines = [
            f'- "{q["quote"][:120]}"' for q in verif.get("quotes", []) if not q["found"]
        ]
        summary = (
            f"{verif.get('quotes_checked', 0)} quoted passages checked; "
            f"{verif.get('quotes_not_found', 0)} not found word for word in the paper."
        )
        markers = verif.get("invalid_markers", [])
        if markers:
            summary += f" Cited markers outside the paper: {markers}."
        text += (
            "\n\n## Verification\n"
            + summary
            + ("\n" + "\n".join(lines) if lines else "")
        )
    cite = review_dict.get("citation_checks")
    if cite is not None:
        lines = [
            f"- {c}: no matching reference" for c in cite.get("unmatched_citations", [])
        ]
        lines += [
            f"- listed but not cited in the text: {r}"
            for r in cite.get("uncited_references", [])
        ]
        text += (
            "\n\n## Citation Checks\n"
            + f"{cite.get('in_text_citations', 0)} in-text citations, {cite.get('references', 0)} references. "
            + f"Method: {cite.get('method', '')}."
            + ("\n" + "\n".join(lines) if lines else "\nNo mismatches found.")
        )
    nov = review_dict.get("novelty")
    if nov is not None:
        lines = [f"- [¶{c['marker']}] {c['sentence']}" for c in nov.get("claims", [])]
        text += (
            "\n\n## Novelty Checks\n"
            + f"{nov.get('claim_status', '')}."
            + ("\n" + "\n".join(lines) if lines else "\nNo novelty claims found.")
        )
        if "overlaps" in nov:
            ov = nov["overlaps"]
            text += (
                f"\nRelated-work title overlap ({nov.get('related_titles_checked', 0)} titles checked): "
                + (
                    "\n"
                    + "\n".join(
                        f"- {o['related']} (similarity {o['similarity']})" for o in ov
                    )
                    if ov
                    else "none above threshold"
                )
            )
    checks = review_dict.get("reference_checks")
    if checks is not None:
        lines = [
            f"- [{i}] {c['reference'][:120]} -- {'; '.join(c['issues'])}"
            for i, c in enumerate(checks, start=1)
            if not c["ok"]
        ]
        summary = f"{len(checks)} references checked (structure only; not verified against any database)."
        text += (
            "\n\n## Reference Checks\n"
            + summary
            + ("\n" + "\n".join(lines) if lines else "\nNo structural issues found.")
        )
    return text


def handle_output(
    result_data: Optional[Union[Dict, str]],
    output_path: Optional[str],
    is_json_output: bool,
) -> bool:
    """Handles formatting and writing/printing the output."""
    output_content: Optional[str] = None
    output_format = "JSON" if is_json_output else "Text"
    success = True  # Assume success unless formatting fails

    if is_json_output:
        # --- JSON Output ---
        if isinstance(result_data, dict):
            try:
                output_content = json.dumps(result_data, indent=4)
            except TypeError as e:
                logger.error(f"Failed to serialize review data to JSON: {e}")
                success = False
        else:
            logger.error(
                f"JSON output requested, but review data is {type(result_data)}. Cannot generate JSON."
            )
            success = False
    else:
        # --- Text Output ---
        if isinstance(result_data, dict):
            logger.debug("Reconstructing text output from parsed data.")
            output_content = format_review_dict_to_text(result_data)
        elif isinstance(result_data, str):
            logger.debug("Using raw cleaned text for output.")
            output_content = result_data
        else:
            logger.error(
                f"Text output requested, but review data is {type(result_data)}. Cannot generate Text."
            )
            success = False

    # Proceed with writing/printing only if formatting succeeded
    if success and output_content is not None:
        if output_path:
            logger.info(
                f"Attempting to save {output_format} review to file: {output_path}"
            )
            write_success = utils.write_text_file(output_path, output_content)
            if write_success:
                print(f"Review successfully saved to: {output_path}", file=sys.stderr)
                return True  # Overall output success
            else:
                logger.error(f"Failed to save review to file: {output_path}")
                print(
                    f"Error: Failed to save review to {output_path}. Check logs.",
                    file=sys.stderr,
                )
                return False  # Output failed
        else:
            # Print to console (stdout)
            print(output_content)  # Print the actual review content to stdout
            return True  # Overall output success
    else:
        # Formatting failed or content was None
        logger.error("Failed to generate output content in the requested format.")
        print(
            "Failed to generate output content in the requested format.",
            file=sys.stderr,
        )
        return False  # Output failed


def show_config() -> str:
    """Returns the effective settings as text. API keys are shown as set or not set, never their values."""

    def mark(value: Any) -> str:
        return "set" if value else "not set"

    lines = [
        f"PeerSight {__version__}",
        f"Config file: {config.DOTENV_PATH or 'none (environment only)'}",
        f"Provider: {config.LLM_PROVIDER}",
        f"Model: {config.PEERSIGHT_MODEL or config.OLLAMA_MODEL}",
        f"Context tokens: {config.MODEL_CONTEXT_TOKENS}",
        f"Ollama URL: {config.OLLAMA_API_URL}",
        f"Ollama num_ctx: {config.OLLAMA_NUM_CTX}",
        f"Ollama timeout (s): {config.OLLAMA_TIMEOUT}",
        f"OpenAI-compatible base URL: {config.OPENAI_BASE_URL}",
        f"OpenAI-compatible API key: {mark(config.API_KEY)}",
        f"Anthropic base URL: {config.ANTHROPIC_BASE_URL}",
        f"Anthropic API key: {mark(config.ANTHROPIC_API_KEY)}",
        f"Max output tokens (Anthropic): {config.PEERSIGHT_MAX_TOKENS}",
    ]
    return "\n".join(lines)


class _Abort(Exception):
    """Raised inside run() for a handled failure that sets exit code 1."""


def run():
    """Main entry point for the CLI application."""
    setup_logging()  # Configure logging first
    if len(sys.argv) > 1 and sys.argv[1] == "config":
        print(show_config())
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "batch":
        batch_parser = argparse.ArgumentParser(
            prog="peersight batch",
            description="Review every supported paper in a folder (not subfolders).",
        )
        batch_parser.add_argument(
            "input_dir", help="Folder with .txt, .pdf, .docx, or .tex papers"
        )
        batch_parser.add_argument(
            "--out-dir", required=True, help="Folder for the reviews and summary.csv"
        )
        batch_parser.add_argument(
            "--json", action="store_true", help="Write JSON instead of text"
        )
        batch_parser.add_argument(
            "--provider", choices=["ollama", "openai", "anthropic"], default=None
        )
        batch_parser.add_argument("--model", default=None)
        batch_parser.add_argument(
            "--reviewers", type=int, choices=[1, 2, 3, 4], default=1
        )
        batch_parser.add_argument("--venue-file", default=None)
        batch_parser.add_argument("--check-references", action="store_true")
        batch_parser.add_argument("-q", "--quiet", action="store_true")
        batch_args = batch_parser.parse_args(sys.argv[2:])
        if batch_args.quiet:
            logging.getLogger().setLevel(logging.ERROR)
        from . import batch as batch_module

        try:
            rows = batch_module.run_batch(
                batch_args.input_dir,
                batch_args.out_dir,
                as_json=batch_args.json,
                review_fn=core.generate_review,
                review_kwargs={
                    "provider_override": batch_args.provider,
                    "model_override": batch_args.model,
                    "reviewers": batch_args.reviewers,
                    "venue_file": batch_args.venue_file,
                    "check_references": batch_args.check_references,
                },
            )
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        if not rows:
            print("No supported papers found in that folder.", file=sys.stderr)
            sys.exit(1)
        ok_count = sum(1 for r in rows if r["status"] == "ok")
        print(
            f"Batch finished: {ok_count} ok, {len(rows) - ok_count} failed. Summary: {batch_args.out_dir}/summary.csv"
        )
        sys.exit(0 if ok_count == len(rows) else 1)
    if len(sys.argv) > 1 and sys.argv[1] == "letter":
        letter_parser = argparse.ArgumentParser(
            prog="peersight letter",
            description="Build a response-to-reviewers draft from a revision plan.",
        )
        letter_parser.add_argument("plan", help="Revision plan JSON (from --plan-out)")
        letter_parser.add_argument(
            "-o", "--output", help="Write the letter to this file"
        )
        letter_parser.add_argument(
            "--title", default="", help="Paper title for the letter"
        )
        letter_args = letter_parser.parse_args(sys.argv[2:])
        try:
            plan = revision.load_plan(letter_args.plan)
        except (OSError, ValueError) as e:
            print(f"Error: could not load plan: {e}", file=sys.stderr)
            sys.exit(1)
        letter = revision.response_letter(plan, letter_args.title)
        if letter_args.output:
            if not utils.write_text_file(letter_args.output, letter):
                print(f"Error: could not write {letter_args.output}", file=sys.stderr)
                sys.exit(1)
            print(f"Response letter saved to: {letter_args.output}", file=sys.stderr)
        else:
            print(letter)
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "web":
        web_parser = argparse.ArgumentParser(
            prog="peersight web", description="Run the local web UI."
        )
        web_parser.add_argument("--host", default="127.0.0.1")
        web_parser.add_argument("--port", type=int, default=8765)
        web_args = web_parser.parse_args(sys.argv[2:])
        web.serve(web_args.host, web_args.port)
        sys.exit(0)
    exit_code = 0  # Default success exit code
    try:
        parser = setup_arg_parser()
        args = parser.parse_args()
        set_logging_level(args.verbose)  # Set level based on args
        if args.quiet:
            logging.getLogger().setLevel(logging.ERROR)

        # --- Log Initial Config ---
        logger.info("--- PeerSight CLI Initializing ---")
        # ... (logging version, effective config, paths - keep this part) ...
        logger.debug(f"PeerSight Version: {__version__}")
        effective_model = args.model if args.model else config.OLLAMA_MODEL
        effective_api_url = args.api_url if args.api_url else config.OLLAMA_API_URL
        effective_temperature = (
            args.temperature
            if args.temperature is not None
            else config.OLLAMA_TEMPERATURE
        )
        effective_top_k = args.top_k
        effective_top_p = args.top_p
        logger.info(
            f"Effective Ollama Model: '{effective_model}' {'(CLI override)' if args.model else '(from config/env)'}"
        )
        logger.info(
            f"Effective Ollama API URL: '{effective_api_url}' {'(CLI override)' if args.api_url else '(from config/env)'}"
        )
        logger.info(
            f"Effective LLM Temperature: {effective_temperature} {'(CLI override)' if args.temperature is not None else '(from config/env)'}"
        )
        logger.info(
            f"Effective LLM Top-K: {effective_top_k if effective_top_k is not None else 'Ollama Default'} {'(CLI override)' if effective_top_k is not None else ''}"
        )
        logger.info(
            f"Effective LLM Top-P: {effective_top_p if effective_top_p is not None else 'Ollama Default'} {'(CLI override)' if effective_top_p is not None else ''}"
        )
        logger.info(f"Processing request for paper: {args.paper_path}")
        output_format = "JSON" if args.json else "Text"
        if args.output:
            logger.info(
                f"Output target: File '{args.output}' (Format: {output_format})"
            )
        else:
            logger.info(f"Output target: Console (Format: {output_format})")

        print("-" * 30, file=sys.stderr)

        previous_plan = None
        if args.previous_plan:
            try:
                previous_plan = revision.load_plan(args.previous_plan)
            except (OSError, ValueError) as e:
                logger.error(
                    f"Could not load previous plan '{args.previous_plan}': {e}"
                )
                print(f"Error: could not load previous plan: {e}", file=sys.stderr)
                raise _Abort() from e

        if args.literature and not args.agent_loop:
            print("Error: --literature needs --agent-loop.", file=sys.stderr)
            raise _Abort()
        if args.literature:
            print(
                "Disclosure: with --literature, search queries built from this paper's "
                f"weaknesses will be sent to {args.literature} over the network. "
                "Nothing else leaves your machine for this search.",
                file=sys.stderr,
            )

        # --- Invoke Core Logic ---
        core_success, result_data = core.generate_review(
            paper_path=args.paper_path,
            model_override=args.model,
            api_url_override=args.api_url,
            temperature_override=args.temperature,
            top_k_override=args.top_k,
            top_p_override=args.top_p,
            perform_web_search=args.search,  # Pass search flag
            search_engine=args.search_engine,  # Pass search engine
            check_references=args.check_references,  # Pass check references flag
            provider_override=args.provider,
            venue_file=args.venue_file,
            review_language=args.review_language,
            reviewers=args.reviewers,
            check_citations_flag=args.check_citations,
            check_novelty_flag=args.check_novelty,
            related_file=args.related,
            build_plan_flag=bool(args.plan_out),
            previous_plan=previous_plan,
            agent_loop=args.agent_loop,
            literature_source=args.literature,
            trace=bool(args.trace_out),
            trace_out=args.trace_out,
        )

        print("-" * 30, file=sys.stderr)

        # --- Handle Output ---
        if core_success and args.plan_out and isinstance(result_data, dict):
            try:
                revision.save_plan(result_data["revision_plan"], args.plan_out)
                print(f"Revision plan saved to: {args.plan_out}", file=sys.stderr)
            except OSError as e:
                logger.error(f"Could not save revision plan: {e}")
                print(f"Error: could not save revision plan: {e}", file=sys.stderr)
        if core_success:
            logger.info("Core review generation successful.")
            output_success = handle_output(result_data, args.output, args.json)
            if output_success:
                logger.info("--- PeerSight CLI Finished Successfully ---")
                exit_code = 0
            else:
                logger.error("--- PeerSight CLI Finished with Output Errors ---")
                exit_code = 1  # Specific exit code for output failure
        else:
            logger.error("--- PeerSight CLI Finished with Generation Errors ---")
            print(
                "Review generation failed during core processing. Check logs.",
                file=sys.stderr,
            )
            exit_code = 1  # Same code for core or output failure? Maybe distinguish? Let's use 1 for now.

    except _Abort:
        # A handled failure. Set the exit code here: a sys.exit() inside this
        # block would be overridden by the finally clause below.
        exit_code = 1
    except Exception as e:
        logger.critical(f"An unexpected critical error occurred: {e}", exc_info=True)
        print(
            "\nAn unexpected error occurred. Please check the logs for details.",
            file=sys.stderr,
        )
        exit_code = 2  # Unexpected error code

    finally:
        # Ensure sys.exit is called outside the main try block if needed
        # Although calling it inside is also common practice.
        sys.exit(exit_code)


if __name__ == "__main__":
    run()
