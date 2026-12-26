import logging
import re  # For more advanced cleaning if needed
from typing import Any, Dict, Optional

from . import prompts, providers, schema
from .utils import strip_think_blocks

logger = logging.getLogger(__name__)


class EditorAgent:
    """
    Agent responsible for initial paper assessment, like determining specialty.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        api_url: Optional[str] = None,
        temperature: Optional[float] = None,
        provider: Optional[str] = None,
        trace: Optional[Any] = None,
    ):
        self.model = model
        self.api_url = api_url
        self.temperature = temperature
        self.provider = provider
        self.trace = trace

    def _clean_specialty_response(self, raw_response: str) -> str:
        """Cleans the LLM's raw response for the specialty."""
        # Drop model reasoning (<think> blocks) before anything else
        cleaned = (strip_think_blocks(raw_response) or "").strip()

        # Remove potential leading/trailing quotes (single or double)
        if (cleaned.startswith('"') and cleaned.endswith('"')) or (
            cleaned.startswith("'") and cleaned.endswith("'")
        ):
            cleaned = cleaned[1:-1]

        # Remove common LLM preamble/postamble if it slips through
        # (More robust cleaning could use regex for specific patterns)
        phrases_to_remove = [
            "The academic specialty is:",
            "Academic Specialty:",
            "Specialty:",
            "Primary Field - Sub-Field:",
            "Primary Field:",
            "The determined specialty is ",
            "I would classify this as ",
            "This paper falls under ",
        ]
        for phrase in phrases_to_remove:
            if cleaned.lower().startswith(phrase.lower()):
                cleaned = cleaned[len(phrase) :].strip()
            # Could also check endswith if needed

        # Basic format validation (optional, can be expanded)
        # Example: Check if it contains at least one word
        if not cleaned or not re.search(
            r"\w", cleaned
        ):  # Check for at least one word character
            logger.warning(
                f"Cleaned specialty string '{cleaned}' appears invalid (empty or no words)."
            )
            return "General Academic"  # Fallback if cleaning results in invalid string

        # Capitalize words for consistency (e.g., "computer science - artificial intelligence" -> "Computer Science - Artificial Intelligence")
        # Simple capitalization of first letter of each word, handles hyphens ok.
        parts = cleaned.split(" - ")
        capitalized_parts = []
        for part in parts:
            capitalized_parts.append(
                " ".join(word.capitalize() for word in part.split())
            )

        cleaned = " - ".join(capitalized_parts)

        return cleaned.strip()

    def determine_paper_specialty(
        self, paper_abstract: str, paper_keywords: Optional[str] = None
    ) -> Optional[str]:
        """
        Uses an LLM to determine the likely academic specialty of the paper.
        """
        if not paper_abstract:
            logger.error("Cannot determine specialty without paper abstract.")
            return None

        prompt_text = prompts.format_specialty_determination_prompt(
            paper_abstract, paper_keywords
        )
        logger.info("Determining paper specialty using LLM...")
        logger.debug(f"Specialty determination prompt: {prompt_text[:500]}...")

        raw_response = providers.generate(
            prompt=prompt_text,
            model=self.model,
            api_url=self.api_url,
            provider=self.provider,
            temperature=self.temperature if self.temperature is not None else 0.3,
            trace=self.trace,
            purpose="specialty",
        )

        if not raw_response:
            logger.error("Failed to get response from LLM for specialty determination.")
            return None

        determined_specialty = self._clean_specialty_response(raw_response)

        if (
            not determined_specialty
            or determined_specialty.lower() == "general academic"
        ):  # Check if cleaning defaulted
            logger.warning(
                "LLM response for specialty was empty or invalid after cleaning. Using fallback."
            )
            return "General Academic"  # Return fallback if cleaning results in empty or default

        logger.info(f"Editor Agent determined specialty: {determined_specialty}")
        return determined_specialty


class ReviewerAgent:
    """
    Agent responsible for generating the detailed academic peer review.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        api_url: Optional[str] = None,
        temperature: Optional[float] = None,
        top_k: Optional[int] = None,
        top_p: Optional[float] = None,
        provider: Optional[str] = None,
        trace: Optional[Any] = None,
    ):
        self.model = model
        self.api_url = api_url
        self.temperature = temperature
        self.top_k = top_k
        self.top_p = top_p
        self.provider = provider
        self.trace = trace  # trace.Trace or None

    def supports_structured_output(self) -> bool:
        """True when the configured provider can constrain output to the review schema."""
        try:
            return providers.get_provider(
                self.provider, api_url=self.api_url
            ).supports_json_schema
        except providers.ProviderError:
            return False

    def generate_review(
        self,
        paper_content: str,
        paper_specialty: str,
        venue_block: str = "",
        language_rule: str = "",
        focus_block: str = "",
        structured: bool = False,
    ) -> Optional[str]:
        """
        Uses an LLM to generate a review.

        With structured=True and a provider that supports it, the output is
        constrained to schema.REVIEW_SCHEMA. The caller must still validate it
        (schema.parse_structured) and fall back to text parsing if validation fails.

        Returns:
            The raw model output, or None on failure.
        """
        if not paper_content:
            logger.error("Cannot generate review without paper content.")
            return None

        use_schema = structured and self.supports_structured_output()
        prompt_text = prompts.format_strict_review_prompt(
            paper_content, paper_specialty, venue_block, language_rule, focus_block
        )
        if use_schema:
            prompt_text += prompts.STRUCTURED_OUTPUT_INSTRUCTIONS
        logger.info(f"Generating review for paper in specialty: {paper_specialty}...")
        logger.debug(f"Strict review prompt (first 500 chars): {prompt_text[:500]}...")

        raw_response = providers.generate(
            prompt=prompt_text,
            model=self.model,
            api_url=self.api_url,
            provider=self.provider,
            temperature=self.temperature,  # Use instance temperature
            top_k=self.top_k,
            top_p=self.top_p,
            json_schema=schema.REVIEW_SCHEMA if use_schema else None,
            trace=self.trace,
            purpose="review",
        )

        if not raw_response:
            logger.error("Failed to get response from LLM for review generation.")
            return None

        # Raw response is returned; cleaning is handled by the core logic for now
        return raw_response

    def decide(self, prompt: str) -> Optional[str]:
        """Sends one agent-loop prompt. Returns the raw reply (validated by agentic.parse_decision)."""
        use_schema = self.supports_structured_output()
        if use_schema:
            from . import (
                agentic,  # local import: agentic imports this package's helpers
            )

            schema_for_call: Optional[Dict[str, Any]] = agentic.DECISION_SCHEMA
        else:
            schema_for_call = None
        return providers.generate(
            prompt=prompt,
            model=self.model,
            api_url=self.api_url,
            provider=self.provider,
            temperature=0.2,
            json_schema=schema_for_call,
            trace=self.trace,
            purpose="agent_decision",
        )

    def summarize_section(
        self, section_text: str, index: int, total: int
    ) -> Optional[str]:
        """Condenses one section of a long paper into factual notes (no evaluation)."""
        prompt_text = prompts.format_chunk_notes_prompt(section_text, index, total)
        logger.info(f"Condensing section {index} of {total} for long-paper review...")
        notes = providers.generate(
            prompt=prompt_text,
            model=self.model,
            api_url=self.api_url,
            provider=self.provider,
            temperature=0.3,
            trace=self.trace,
            purpose="section_notes",
        )
        return notes.strip() if notes else None
