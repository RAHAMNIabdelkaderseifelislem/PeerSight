import json
import logging
from typing import Callable, Dict, List, Optional, Tuple, Union  # For type hints

from . import (
    agent,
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
    utils,
    venues,
    verification,
)

logger = logging.getLogger(__name__)


def build_review_input(
    paper_content: str,
    max_chars: int,
    summarize: Callable[[str, int, int], Optional[str]],
) -> Tuple[str, bool]:
    """
    Returns (text_for_review_prompt, was_condensed).

    Short papers are returned unchanged. Long papers become: the opening section
    verbatim, then condensed notes for every section in order, trimmed to max_chars.
    summarize(section_text, index, total) returns notes for one section, or None.
    """
    if len(paper_content) <= max_chars:
        return paper_content, False

    chunks = chunking.split_into_chunks(paper_content, max_chars)
    logger.info(
        f"Paper is long ({len(paper_content)} chars); reviewing via {len(chunks)} sections."
    )
    opening_budget = max_chars // 3
    opening = chunks[0][:opening_budget]
    header = (
        "The full paper was too long for one prompt. Below are the opening section "
        "verbatim, then condensed notes covering every section in order."
    )
    notes_parts = []
    for index, chunk in enumerate(chunks, start=1):
        notes = summarize(chunk, index, len(chunks))
        if not notes:
            logger.warning(f"No notes produced for section {index} of {len(chunks)}.")
            notes = "(notes unavailable for this section)"
        notes_parts.append(f"[Section {index} of {len(chunks)} notes]\n{notes}")

    combined = "\n\n".join(
        [header, f"[Opening section, verbatim]\n{opening}", *notes_parts]
    )
    if len(combined) > max_chars:
        logger.warning(
            f"Condensed input ({len(combined)} chars) exceeds the budget ({max_chars}); truncating."
        )
        combined = combined[:max_chars]
    return combined, True


_PANEL_FIELDS = ("summary", "strengths", "weaknesses", "recommendation")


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
    panel = [{"persona": primary_persona, "parsed": True}]
    panel[0].update({k: primary.get(k, "") for k in _PANEL_FIELDS})
    for name in extra_personas:
        logger.info(f"Running extra reviewer: {name}")
        raw = reviewer_agent.generate_review(
            review_input,
            specialty,
            venue_block,
            language_rule,
            focus_block=personas.focus_block(name),
        )
        cleaned = utils.clean_llm_output(raw) if raw else None
        parsed = parser.parse_review_text(cleaned) if cleaned else None
        if parsed is None:
            logger.warning(
                f"Reviewer '{name}' output could not be parsed; keeping raw text."
            )
            panel.append({"persona": name, "parsed": False, "text": cleaned or ""})
        else:
            entry = {"persona": name, "parsed": True}
            entry.update({k: parsed.get(k, "") for k in _PANEL_FIELDS})
            panel.append(entry)
    return panel


# Modify return type hint
# Add temperature parameter
def generate_review(
    paper_path: str,
    model_override: Optional[str] = None,
    api_url_override: Optional[str] = None,
    temperature_override: Optional[float] = None,
    top_k_override: Optional[int] = None,  # Add top_k
    top_p_override: Optional[float] = None,  # Add top_p
    perform_web_search: bool = False,  # New flag, default to False
    search_engine: str = "google_scholar",  # Default search engine
    check_references: bool = False,  # New flag
    provider_override: Optional[str] = None,  # "ollama" (default) or "openai"
    venue_file: Optional[str] = None,  # Path to a venue profile (v0.4)
    review_language: str = "auto",  # auto, en, fr, or ar (v0.6)
    reviewers: int = 1,  # Panel size, 1 to 4 (v0.7)
    check_citations_flag: bool = False,  # In-text vs reference list (v0.7)
    check_novelty_flag: bool = False,  # Novelty claim listing (v0.7)
    related_file: Optional[str] = None,  # Related-work titles, one per line (v0.7)
    build_plan_flag: bool = False,  # Add a revision plan to the output (v0.8)
    previous_plan: Optional[
        Dict
    ] = None,  # Plan from an earlier round: re-review mode (v0.8)
) -> Tuple[bool, Optional[Union[Dict, str]]]:
    """
    Orchestrates the academic paper review generation process.
    Accepts optional overrides for model, API URL, and temperature.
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
    related_titles: Optional[List[str]] = None
    if related_file:
        try:
            with open(related_file, "r", encoding="utf-8") as fh:
                related_titles = [ln.strip() for ln in fh if ln.strip()][:500]
        except OSError as e:
            logger.error(f"Could not read related-work file '{related_file}': {e}")
            return False, None
    # ... (log model/URL overrides) ...
    if model_override:
        logger.debug(f"Using CLI model override: {model_override}")
    if api_url_override:
        logger.debug(f"Using CLI API URL override: {api_url_override}")
    # Log temp override if present
    if temperature_override is not None:
        logger.debug(f"Using CLI temperature override: {temperature_override}")
    if top_k_override is not None:
        logger.debug(f"Using CLI top_k override: {top_k_override}")
    if top_p_override is not None:
        logger.debug(f"Using CLI top_p override: {top_p_override}")

    # 1. Read Paper Content
    paper_content = utils.read_paper_file(paper_path)  # Changed this line
    paper_length = 0
    if paper_content is not None:
        paper_length = len(paper_content)
    else:
        logger.error(
            f"Failed to read paper content from '{paper_path}'. Aborting review."
        )
        return False, None  # Return failure, no data

    logger.info(f"Successfully loaded paper content ({paper_length} characters).")

    extracted_references: List[str] = []
    if check_references:
        logger.info("Attempting to extract references from the paper...")
        reference_section_text = parser.find_reference_section(paper_content)
        if reference_section_text:
            extracted_references = parser.extract_references_from_text(
                reference_section_text
            )
            if not extracted_references:
                logger.warning(
                    "Found a reference section, but could not extract individual references."
                )
        else:
            logger.warning(
                "Could not find a reference section to extract references from."
            )
        if extracted_references:
            logger.info(
                f"Extracted {len(extracted_references)} references. First few: {extracted_references[:3]}"
            )

    if perform_web_search:
        # Naive title extraction: first non-empty line (up to N chars)
        lines = paper_content.splitlines()
        potential_title = ""
        for line in lines:
            if line.strip():
                potential_title = line.strip()[:150]  # Limit title length for query
                break

        if potential_title:
            logger.info(
                f"Attempting web search for potential title: '{potential_title}' on {search_engine}"
            )
            utils.open_search_for_paper(potential_title, search_engine=search_engine)
            # Note: This opens the browser and continues. It doesn't wait or parse results yet.
        else:
            logger.warning(
                "Could not determine a title for web search from paper content."
            )

    # 2. Determine Paper Specialty using EditorAgent
    first_double_newline = paper_content.find("\n\n")
    paper_abstract_for_specialty = (
        paper_content[:first_double_newline].strip()
        if first_double_newline != -1 and first_double_newline < 1500
        else paper_content[:1000].strip()
    )
    logger.debug(
        f"Using pseudo-abstract for specialty: '{paper_abstract_for_specialty[:100]}...'"
    )

    editor_llm_temp = 0.3  # Low temp for classification
    editor_agent = agent.EditorAgent(
        model=model_override,
        api_url=api_url_override,
        temperature=editor_llm_temp,
        provider=provider_override,
    )
    determined_specialty = editor_agent.determine_paper_specialty(
        paper_abstract_for_specialty
    )
    if not determined_specialty:  # If None or empty from agent after cleaning
        logger.warning(
            "Could not determine paper specialty via EditorAgent. Defaulting to 'General Academic'."
        )
        determined_specialty = "General Academic"
    logger.info(f"Paper specialty determined as: {determined_specialty}")

    # 3. Generate Review using ReviewerAgent
    logger.info("Instantiating ReviewerAgent...")
    reviewer_agent = agent.ReviewerAgent(
        model=model_override,
        api_url=api_url_override,
        temperature=temperature_override,  # Use main temp CLI/config override
        top_k=top_k_override,
        top_p=top_p_override,
        provider=provider_override,
    )
    venue_profile = None
    venue_block = ""
    if venue_file:
        try:
            venue_profile = venues.load_venue_file(venue_file)
            venue_block = venues.venue_prompt_block(venue_profile)
        except (OSError, ValueError) as e:
            logger.error(f"Could not load venue profile '{venue_file}': {e}")
            return False, None
    # Number paragraphs so the review can cite them as evidence (v0.4)
    numbered_paper = evidence.number_paragraphs(paper_content)
    paragraph_count = evidence.count_paragraphs(paper_content)
    # Long papers are condensed section by section so they fit the context window (issue #3)
    max_chars = budget.paper_char_budget(config.MODEL_CONTEXT_TOKENS)
    review_input, was_condensed = build_review_input(
        numbered_paper,
        max_chars,
        summarize=lambda text, i, n: reviewer_agent.summarize_section(text, i, n),
    )
    if was_condensed:
        logger.info("Review input was condensed to fit the context window.")

    # Call the ReviewerAgent's generate_review method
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
    raw_review_output = reviewer_agent.generate_review(
        review_input,
        determined_specialty,
        venue_block,
        language_rule,
        focus_block=primary_focus,
    )

    if not raw_review_output:
        logger.error("ReviewerAgent failed to generate review output from LLM.")
        return False, None
    logger.info("Received raw response from LLM via ReviewerAgent.")

    # 4. Clean LLM Output (remains the same, operates on raw_review_output)
    cleaned_review_text = utils.clean_llm_output(raw_review_output)
    if not cleaned_review_text:
        logger.error("Review text is empty after cleaning process.")
        return False, None
    logger.info("Cleaned LLM review response successfully.")

    invalid_markers = evidence.find_invalid_markers(
        cleaned_review_text, paragraph_count
    )
    if invalid_markers:
        logger.warning(
            f"Review cites paragraph markers that are not in the paper: {invalid_markers}"
        )

    # 5. Parse Cleaned Text (remains the same)
    parsed_review = parser.parse_review_text(cleaned_review_text)
    if parsed_review is None:
        logger.error(
            "Failed to parse cleaned review text. Returning raw cleaned text instead."
        )
        return True, cleaned_review_text
    else:
        if check_references:
            checks = reference_checks.check_references(extracted_references)
            parsed_review["reference_checks"] = [c.to_dict() for c in checks]
        if venue_profile is not None:
            format_report = format_checks.check_format(paper_content, venue_profile)
            parsed_review["format_report"] = format_checks.report_to_dict(format_report)
            logger.info(
                f"Reference structure check: {reference_checks.summarize(checks)}"
            )
        parsed_review["verification"] = verification.build_report(
            cleaned_review_text, paper_content, paragraph_count
        )
        if check_citations_flag:
            parsed_review["citation_checks"] = citations.check_citations(paper_content)
        if check_novelty_flag or related_titles is not None:
            parsed_review["novelty"] = novelty.build_report(
                paper_content, related_titles
            )
        if previous_plan is not None:
            parsed_review["re_review"] = revision.compare_rounds(
                previous_plan, parsed_review
            )
        if build_plan_flag:
            parsed_review["revision_plan"] = revision.build_plan(parsed_review)
        if len(persona_names) > 1:
            parsed_review["panel"] = _run_panel(
                parsed_review,
                persona_names[0],
                persona_names[1:],
                reviewer_agent,
                review_input,
                determined_specialty,
                venue_block,
                language_rule,
            )
        logger.info("Successfully parsed review into structured data.")
        logger.debug(f"Parsed Review Data:\n{json.dumps(parsed_review, indent=2)}")
        return True, parsed_review
