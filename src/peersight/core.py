"""
Review pipeline. generate_review() runs the stages in order:

    load paper -> references -> specialty -> review input -> reviewer(s)
    -> validate output -> optional agent loop -> checks and extras

Each stage is a function with typed inputs and outputs. generate_review()
keeps its original signature and return value: (True, dict), (True, text) when
the output cannot be parsed, or (False, None) on failure.
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from . import (
    agent,
    agentic,
    budget,
    chunking,
    citations,
    config,
    evidence,
    format_checks,
    language,
    novelty,
    parser,
    personas,
    reference_checks,
    revision,
    schema,
    utils,
    venues,
    verification,
)
from . import trace as trace_mod

logger = logging.getLogger(__name__)

_PANEL_FIELDS = ("summary", "strengths", "weaknesses", "recommendation")
_REVIEW_INPUT_HEADER = (
    "The full paper was too long for one prompt. Below are the opening section "
    "verbatim, then condensed notes covering every section in order."
)
_OPENING_CUT_MARK = (
    "\n[... the opening section was cut here. The notes below cover the rest.]"
)
_NOTES_SHORTENED_MARK = " [notes shortened to fit]"
_MIN_NOTE_CHARS = len(_NOTES_SHORTENED_MARK) + 10  # room for the marker plus some text


@dataclass
class ReviewInput:
    """The text sent to the reviewer, and what was done to fit it."""

    text: str
    condensed: bool
    sections: int = 0
    shortened_sections: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "condensed": self.condensed,
            "sections": self.sections,
            "shortened_sections": self.shortened_sections,
        }


@dataclass
class ReviewOutcome:
    """Output of one reviewer call."""

    parsed: Optional[Dict[str, str]]
    text: Optional[str]
    output_format: str  # "structured", "text", or "none"


@dataclass
class PipelineContext:
    """Settings shared by the stages of one run."""

    model: Optional[str]
    api_url: Optional[str]
    temperature: Optional[float]
    top_k: Optional[int]
    top_p: Optional[float]
    provider: Optional[str]
    trace: Optional[trace_mod.Trace] = None
    notes: Dict[str, Any] = field(default_factory=dict)


# --- long papers -----------------------------------------------------------


def build_review_input_detailed(
    paper_content: str,
    max_chars: int,
    summarize: Callable[[str, int, int], Optional[str]],
) -> ReviewInput:
    """
    Fits a paper into max_chars without dropping any section.

    Short papers are returned unchanged. Long papers become: the opening section
    verbatim (cut with a visible marker if it is too long), then notes for every
    section in order. If the notes do not fit, each one is shortened equally and
    marked, so later sections are never removed. If the budget cannot hold a
    short note for every section, ValueError is raised instead of cutting text.
    """
    if len(paper_content) <= max_chars:
        return ReviewInput(paper_content, False)

    chunks = chunking.split_into_chunks(paper_content, max_chars)
    total = len(chunks)
    logger.info(
        f"Paper is long ({len(paper_content)} chars); reviewing via {total} sections."
    )
    opening_budget = max_chars // 3
    opening = chunks[0][:opening_budget]
    if len(chunks[0]) > opening_budget:
        opening += _OPENING_CUT_MARK
        logger.warning(
            "The opening section is longer than its share of the input budget; it is cut."
        )
    opening_block = f"[Opening section, verbatim]\n{opening}"

    notes_list: List[str] = []
    for index, chunk in enumerate(chunks, start=1):
        notes = summarize(chunk, index, total)
        if not notes:
            logger.warning(f"No notes produced for section {index} of {total}.")
            notes = "(notes unavailable for this section)"
        notes_list.append(notes)

    labels = [f"[Section {i} of {total} notes]\n" for i in range(1, total + 1)]
    overhead = len("\n\n".join([_REVIEW_INPUT_HEADER, opening_block, *labels]))
    per_note = (max_chars - overhead) // total
    if per_note < _MIN_NOTE_CHARS:
        raise ValueError(
            f"The paper has {total} sections and the input budget is {max_chars} characters. "
            "Use a model with a larger context window."
        )

    shortened = 0
    parts: List[str] = []
    for label, notes in zip(labels, notes_list):
        body = notes
        if len(body) > per_note:
            keep = per_note - len(_NOTES_SHORTENED_MARK)
            body = body[: max(keep, 0)].rstrip() + _NOTES_SHORTENED_MARK
            shortened += 1
        parts.append(label + body)
    if shortened:
        logger.warning(
            f"Notes for {shortened} of {total} sections were shortened to fit the input budget."
        )
    text = "\n\n".join([_REVIEW_INPUT_HEADER, opening_block, *parts])
    if (
        len(text) > max_chars
    ):  # defensive: the accounting above should make this impossible
        raise ValueError("Condensed input exceeds the budget.")
    return ReviewInput(text, True, sections=total, shortened_sections=shortened)


def build_review_input(
    paper_content: str,
    max_chars: int,
    summarize: Callable[[str, int, int], Optional[str]],
) -> Tuple[str, bool]:
    """Returns (text_for_review_prompt, was_condensed). See build_review_input_detailed."""
    result = build_review_input_detailed(paper_content, max_chars, summarize)
    return result.text, result.condensed


# --- reviewer calls --------------------------------------------------------


def _review_once(
    reviewer: agent.ReviewerAgent,
    review_input: str,
    specialty: str,
    venue_block: str,
    language_rule: str,
    focus_block: str,
) -> ReviewOutcome:
    """
    One reviewer call. Structured output is validated first; if it is absent or
    invalid, the same reply is parsed as text. There is no second model call.
    """
    raw = reviewer.generate_review(
        review_input,
        specialty,
        venue_block,
        language_rule,
        focus_block=focus_block,
        structured=True,
    )
    if not raw:
        return ReviewOutcome(None, None, "none")
    cleaned = utils.clean_llm_output(raw)
    if not cleaned:
        return ReviewOutcome(None, None, "none")
    structured = schema.parse_structured(cleaned)
    if structured is not None:
        return ReviewOutcome(structured, cleaned, "structured")
    return ReviewOutcome(parser.parse_review_text(cleaned), cleaned, "text")


def _run_panel(
    primary: Dict,
    primary_persona: str,
    extra_personas: List[str],
    reviewer_agent: agent.ReviewerAgent,
    review_input: str,
    specialty: str,
    venue_block: str,
    language_rule: str,
) -> List[Dict]:
    """Runs the extra reviewers and returns one entry per reviewer, primary first."""
    panel: List[Dict[str, Any]] = [{"persona": primary_persona, "parsed": True}]
    panel[0].update({k: primary.get(k, "") for k in _PANEL_FIELDS})
    for name in extra_personas:
        logger.info(f"Running extra reviewer: {name}")
        outcome = _review_once(
            reviewer_agent,
            review_input,
            specialty,
            venue_block,
            language_rule,
            personas.focus_block(name),
        )
        if outcome.parsed is None:
            logger.warning(
                f"Reviewer '{name}' output could not be parsed; keeping raw text."
            )
            panel.append({"persona": name, "parsed": False, "text": outcome.text or ""})
        else:
            entry: Dict[str, Any] = {"persona": name, "parsed": True}
            entry.update({k: outcome.parsed.get(k, "") for k in _PANEL_FIELDS})
            panel.append(entry)
    return panel


# --- stages -----------------------------------------------------------------


def _load_related_titles(
    related_file: Optional[str],
) -> Tuple[bool, Optional[List[str]]]:
    if not related_file:
        return True, None
    try:
        with open(related_file, "r", encoding="utf-8") as fh:
            return True, [ln.strip() for ln in fh if ln.strip()][:500]
    except OSError as e:
        logger.error(f"Could not read related-work file '{related_file}': {e}")
        return False, None


def _load_paper(paper_path: str) -> Optional[str]:
    paper_content = utils.read_paper_file(paper_path)
    if paper_content is None:
        logger.error(
            f"Failed to read paper content from '{paper_path}'. Aborting review."
        )
        return None
    logger.info(f"Successfully loaded paper content ({len(paper_content)} characters).")
    return paper_content


def _extract_references(paper_content: str) -> List[str]:
    logger.info("Attempting to extract references from the paper...")
    reference_section_text = parser.find_reference_section(paper_content)
    if not reference_section_text:
        logger.warning("Could not find a reference section to extract references from.")
        return []
    references = parser.extract_references_from_text(reference_section_text)
    if not references:
        logger.warning(
            "Found a reference section, but could not extract individual references."
        )
    else:
        logger.info(
            f"Extracted {len(references)} references. First few: {references[:3]}"
        )
    return references


def _search_for_paper(paper_content: str, search_engine: str) -> None:
    """Opens a browser search for the first line of the paper. Does not parse results."""
    potential_title = ""
    for line in paper_content.splitlines():
        if line.strip():
            potential_title = line.strip()[:150]
            break
    if not potential_title:
        logger.warning("Could not determine a title for web search from paper content.")
        return
    logger.info(
        f"Attempting web search for potential title: '{potential_title}' on {search_engine}"
    )
    utils.open_search_for_paper(potential_title, search_engine=search_engine)


def _determine_specialty(
    paper_content: str,
    ctx: PipelineContext,
) -> str:
    first_double_newline = paper_content.find("\n\n")
    abstract = (
        paper_content[:first_double_newline].strip()
        if first_double_newline != -1 and first_double_newline < 1500
        else paper_content[:1000].strip()
    )
    editor_agent = agent.EditorAgent(
        model=ctx.model,
        api_url=ctx.api_url,
        temperature=0.3,  # Low temperature for classification
        provider=ctx.provider,
        trace=ctx.trace,
    )
    specialty = editor_agent.determine_paper_specialty(abstract)
    if not specialty:
        logger.warning(
            "Could not determine paper specialty via EditorAgent. Defaulting to 'General Academic'."
        )
        specialty = "General Academic"
    logger.info(f"Paper specialty determined as: {specialty}")
    return specialty


def _load_venue(
    venue_file: Optional[str],
) -> Tuple[bool, Optional[venues.VenueProfile], str]:
    if not venue_file:
        return True, None, ""
    try:
        profile = venues.load_venue_file(venue_file)
    except (OSError, ValueError) as e:
        logger.error(f"Could not load venue profile '{venue_file}': {e}")
        return False, None, ""
    return True, profile, venues.venue_prompt_block(profile)


def _prepare_review_input(
    paper_content: str,
    reviewer: agent.ReviewerAgent,
) -> Optional[ReviewInput]:
    numbered = evidence.number_paragraphs(paper_content)
    max_chars = budget.paper_char_budget(config.MODEL_CONTEXT_TOKENS)
    try:
        review_input = build_review_input_detailed(
            numbered,
            max_chars,
            summarize=lambda text, i, n: reviewer.summarize_section(text, i, n),
        )
    except ValueError as e:
        logger.error(str(e))
        return None
    if review_input.condensed:
        logger.info("Review input was condensed to fit the context window.")
    return review_input


def _run_reviewer(
    review_input: str,
    specialty: str,
    venue_block: str,
    language_rule: str,
    reviewer: agent.ReviewerAgent,
    focus_block: str,
) -> ReviewOutcome:
    return _review_once(
        reviewer, review_input, specialty, venue_block, language_rule, focus_block
    )


def _apply_agent_loop(
    parsed: Dict[str, Any],
    paper_content: str,
    reviewer: agent.ReviewerAgent,
    limits: agentic.LoopLimits,
    trace: Optional[trace_mod.Trace],
) -> None:
    """Keeps, revises or drops each weakness. Updates parsed in place."""
    original = str(parsed.get("weaknesses", ""))
    items = agentic.split_weaknesses(original)
    if not items:
        return
    result = agentic.run(
        items,
        numbered_paper=evidence.number_paragraphs(paper_content),
        ask=reviewer.decide,
        limits=limits,
        trace=trace,
    )
    parsed["weaknesses_original"] = original
    if result["weaknesses"]:
        parsed["weaknesses"] = result["weaknesses"]
    else:
        # Every weakness was dropped. Keep the original text so the output is not empty.
        logger.warning(
            "The agent loop dropped every weakness; the original text is kept."
        )
        result["all_dropped"] = True
    parsed["agent_loop"] = result


def _postprocess(
    parsed: Dict[str, Any],
    *,
    paper_content: str,
    cleaned_review_text: str,
    paragraph_count: int,
    extracted_references: List[str],
    venue_profile: Optional[venues.VenueProfile],
    check_references: bool,
    check_citations_flag: bool,
    check_novelty_flag: bool,
    related_titles: Optional[List[str]],
    previous_plan: Optional[Dict],
    build_plan_flag: bool,
) -> None:
    """Adds the optional checks and extras to the parsed review."""
    if check_references:
        checks = reference_checks.check_references(extracted_references)
        parsed["reference_checks"] = [c.to_dict() for c in checks]
        logger.info(f"Reference structure check: {reference_checks.summarize(checks)}")
    if venue_profile is not None:
        format_report = format_checks.check_format(paper_content, venue_profile)
        parsed["format_report"] = format_checks.report_to_dict(format_report)
    parsed["verification"] = verification.build_report(
        cleaned_review_text, paper_content, paragraph_count
    )
    if check_citations_flag:
        parsed["citation_checks"] = citations.check_citations(paper_content)
    if check_novelty_flag or related_titles is not None:
        parsed["novelty"] = novelty.build_report(paper_content, related_titles)
    if previous_plan is not None:
        parsed["re_review"] = revision.compare_rounds(previous_plan, parsed)
    if build_plan_flag:
        parsed["revision_plan"] = revision.build_plan(parsed)


# --- entry point --------------------------------------------------------------


def generate_review(
    paper_path: str,
    model_override: Optional[str] = None,
    api_url_override: Optional[str] = None,
    temperature_override: Optional[float] = None,
    top_k_override: Optional[int] = None,
    top_p_override: Optional[float] = None,
    perform_web_search: bool = False,
    search_engine: str = "google_scholar",
    check_references: bool = False,
    provider_override: Optional[str] = None,
    venue_file: Optional[str] = None,
    review_language: str = "auto",
    reviewers: int = 1,
    check_citations_flag: bool = False,
    check_novelty_flag: bool = False,
    related_file: Optional[str] = None,
    build_plan_flag: bool = False,
    previous_plan: Optional[Dict] = None,
    agent_loop: bool = False,
    agent_max_steps: int = 4,
    agent_max_tokens: int = 20000,
    literature_source: Optional[str] = None,
    trace: bool = False,
    trace_out: Optional[str] = None,
) -> Tuple[bool, Optional[Union[Dict, str]]]:
    """
    Runs the review pipeline for one paper.

    New options (all off by default):
      agent_loop: check each weakness with bounded tool use (see agentic.py).
      literature_source: "arxiv" or "semantic_scholar". Sends query text to that
        service. Requires agent_loop.
      trace: include a trace of model and tool calls in the result.
      trace_out: also write the trace to this file as JSON lines.
    """
    logger.info(f"Starting review generation for: {paper_path}")
    try:
        persona_names = personas.panel_names(reviewers)
    except ValueError as e:
        logger.error(str(e))
        return False, None
    if previous_plan is not None:
        try:
            previous_plan = revision.validate_plan(previous_plan)
        except ValueError as e:
            logger.error(f"Invalid previous revision plan: {e}")
            return False, None
    if literature_source is not None and literature_source not in (
        "arxiv",
        "semantic_scholar",
    ):
        logger.error(f"Unknown literature source '{literature_source}'.")
        return False, None
    if literature_source is not None and not agent_loop:
        logger.error("A literature source needs the agent loop (agent_loop=True).")
        return False, None
    ok, related_titles = _load_related_titles(related_file)
    if not ok:
        return False, None

    paper_content = _load_paper(paper_path)
    if paper_content is None:
        return False, None

    trace_log = trace_mod.Trace() if (trace or trace_out) else None
    ctx = PipelineContext(
        model=model_override,
        api_url=api_url_override,
        temperature=temperature_override,
        top_k=top_k_override,
        top_p=top_p_override,
        provider=provider_override,
        trace=trace_log,
    )

    extracted_references = (
        _extract_references(paper_content) if check_references else []
    )

    if perform_web_search:
        _search_for_paper(paper_content, search_engine)

    specialty = _determine_specialty(paper_content, ctx)

    reviewer = agent.ReviewerAgent(
        model=ctx.model,
        api_url=ctx.api_url,
        temperature=ctx.temperature,
        top_k=ctx.top_k,
        top_p=ctx.top_p,
        provider=ctx.provider,
        trace=ctx.trace,
    )

    ok, venue_profile, venue_block = _load_venue(venue_file)
    if not ok:
        return False, None

    review_input = _prepare_review_input(paper_content, reviewer)
    if review_input is None:
        return False, None

    try:
        chosen_language = language.resolve_language(review_language, paper_content)
    except ValueError as e:
        logger.error(str(e))
        return False, None
    logger.info(f"Review language: {chosen_language}")
    language_rule = language.language_instruction(chosen_language)

    primary_focus = personas.focus_block(persona_names[0])
    if previous_plan is not None:
        context = revision.reviewer_context(previous_plan)
        primary_focus = f"{primary_focus}\n\n{context}" if primary_focus else context

    outcome = _run_reviewer(
        review_input.text,
        specialty,
        venue_block,
        language_rule,
        reviewer,
        primary_focus,
    )
    if outcome.output_format == "none":
        logger.error("ReviewerAgent failed to generate review output from LLM.")
        return False, None
    cleaned_review_text = outcome.text or ""
    if not cleaned_review_text:
        logger.error("Review text is empty after cleaning process.")
        return False, None
    logger.info("Cleaned LLM review response successfully.")

    paragraph_count = evidence.count_paragraphs(paper_content)
    invalid_markers = evidence.find_invalid_markers(
        cleaned_review_text, paragraph_count
    )
    if invalid_markers:
        logger.warning(
            f"Review cites paragraph markers that are not in the paper: {invalid_markers}"
        )

    if outcome.parsed is None:
        logger.error(
            "Failed to parse cleaned review text. Returning raw cleaned text instead."
        )
        return True, _with_trace(cleaned_review_text, trace_log, trace_out)

    parsed: Dict[str, Any] = dict(outcome.parsed)
    parsed["output_format"] = outcome.output_format
    parsed["input"] = review_input.to_dict()

    if agent_loop:
        if literature_source is not None:
            logger.warning(
                "Literature search is on: search queries built from the weaknesses are sent to "
                f"{literature_source}."
            )
        _apply_agent_loop(
            parsed,
            paper_content,
            reviewer,
            agentic.LoopLimits(
                max_steps=agent_max_steps,
                max_tokens=agent_max_tokens,
                literature_source=literature_source,
            ),
            trace_log,
        )

    _postprocess(
        parsed,
        paper_content=paper_content,
        cleaned_review_text=cleaned_review_text,
        paragraph_count=paragraph_count,
        extracted_references=extracted_references,
        venue_profile=venue_profile,
        check_references=check_references,
        check_citations_flag=check_citations_flag,
        check_novelty_flag=check_novelty_flag,
        related_titles=related_titles,
        previous_plan=previous_plan,
        build_plan_flag=build_plan_flag,
    )

    if len(persona_names) > 1:
        parsed["panel"] = _run_panel(
            parsed,
            persona_names[0],
            persona_names[1:],
            reviewer,
            review_input.text,
            specialty,
            venue_block,
            language_rule,
        )

    logger.info("Successfully parsed review into structured data.")
    logger.debug(f"Parsed Review Data:\n{json.dumps(parsed, indent=2, default=str)}")
    return True, _with_trace(parsed, trace_log, trace_out)


def _with_trace(
    result: Union[Dict[str, Any], str],
    trace_log: Optional[trace_mod.Trace],
    trace_out: Optional[str],
) -> Union[Dict[str, Any], str]:
    """Attaches the trace to a dict result and writes it to trace_out if asked."""
    if trace_log is None:
        return result
    if trace_out:
        try:
            trace_log.write_jsonl(trace_out)
        except OSError as e:
            logger.error(f"Could not write trace to '{trace_out}': {e}")
    if isinstance(result, dict):
        result["trace"] = trace_log.events()
    return result
