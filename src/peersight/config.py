import logging
import os
from typing import Optional, Type, TypeVar

from dotenv import load_dotenv

logger = logging.getLogger(__name__)
_T = TypeVar("_T", int, float)


def _env_number(name: str, default: _T, cast: Type[_T]) -> _T:
    """
    Reads a numeric environment variable. A malformed value logs a warning and
    falls back to the default instead of crashing the CLI at import time.
    """
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return cast(raw)
    except ValueError:
        logger.warning(
            f"Ignoring invalid {name}={raw!r} (expected {cast.__name__}); using {default}."
        )
        return default


def _find_dotenv() -> Optional[str]:
    """
    Returns the first existing .env file in this precedence order:
      1. $PEERSIGHT_ENV (explicit path)
      2. ./.env in the current working directory
      3. ~/.config/peersight/.env (user config)
      4. <source tree>/.env (package-relative; only works from a source checkout)
    """
    candidates = [
        os.getenv("PEERSIGHT_ENV"),
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.expanduser("~"), ".config", "peersight", ".env"),
        os.path.join(os.path.dirname(__file__), "..", "..", ".env"),
    ]
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return os.path.abspath(candidate)
    return None


DOTENV_PATH = _find_dotenv()
if DOTENV_PATH:
    load_dotenv(dotenv_path=DOTENV_PATH)

# --- Ollama Configuration ---
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:latest")
OLLAMA_API_URL = os.getenv("OLLAMA_API_URL", "http://localhost:11434/api/generate")
OLLAMA_TEMPERATURE = _env_number("OLLAMA_TEMPERATURE", 0.7, float)
# Add top_k and top_p defaults (Ollama defaults are often high/disabled)
# Use -1 or similar convention to indicate 'not set' / use Ollama's internal default
# Note: Ollama API expects integers for top_k, floats for top_p
OLLAMA_TOP_K = _env_number("OLLAMA_TOP_K", -1, int)  # -1 indicates not set by us
OLLAMA_TOP_P = _env_number("OLLAMA_TOP_P", -1.0, float)  # -1.0 indicates not set by us
# Seconds to wait for one Ollama response (long papers on slow hardware need more)
OLLAMA_TIMEOUT = _env_number("OLLAMA_TIMEOUT", 120, int)
# Context window (tokens) assumed for the model; sets num_ctx and the paper budget
MODEL_CONTEXT_TOKENS = _env_number("PEERSIGHT_CONTEXT_TOKENS", 8192, int)
OLLAMA_NUM_CTX = _env_number("OLLAMA_NUM_CTX", MODEL_CONTEXT_TOKENS, int)

# --- Providers (v0.3) ---
# "ollama" (local, default), "openai" (any OpenAI-compatible /chat/completions API)
LLM_PROVIDER = os.getenv("PEERSIGHT_PROVIDER", "ollama").strip().lower()
# Model name for non-Ollama providers (Ollama uses OLLAMA_MODEL)
PEERSIGHT_MODEL = os.getenv("PEERSIGHT_MODEL") or None
OPENAI_BASE_URL = os.getenv(
    "PEERSIGHT_OPENAI_BASE_URL", "https://api.openai.com/v1"
).rstrip("/")
# API key: read from the environment only; never written to logs or files
API_KEY = os.getenv("PEERSIGHT_API_KEY") or os.getenv("OPENAI_API_KEY") or None
# Anthropic (cloud): key from ANTHROPIC_API_KEY (or PEERSIGHT_API_KEY)
ANTHROPIC_API_KEY = (
    os.getenv("ANTHROPIC_API_KEY") or os.getenv("PEERSIGHT_API_KEY") or None
)
ANTHROPIC_BASE_URL = os.getenv(
    "PEERSIGHT_ANTHROPIC_BASE_URL", "https://api.anthropic.com/v1"
).rstrip("/")
# Anthropic requires max_tokens for every request
PEERSIGHT_MAX_TOKENS = _env_number("PEERSIGHT_MAX_TOKENS", 4096, int)
# Max tokens per minute the OpenAI-compatible provider may use (v0.9). 0 turns pacing off.
PEERSIGHT_TPM_LIMIT = _env_number("PEERSIGHT_TPM_LIMIT", 0, int)


# --- Application Settings ---
DEFAULT_ENCODING = "utf-8"
MAX_PAPER_LENGTH_WARN_THRESHOLD = _env_number(
    "MAX_PAPER_LENGTH_WARN_THRESHOLD", 15000, int
)
