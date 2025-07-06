import os
from typing import Optional

from dotenv import load_dotenv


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
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "deepseek-8b:latest")
OLLAMA_API_URL = os.getenv("OLLAMA_API_URL", "http://localhost:11434/api/generate")
OLLAMA_TEMPERATURE = float(os.getenv("OLLAMA_TEMPERATURE", 0.7))
# Add top_k and top_p defaults (Ollama defaults are often high/disabled)
# Use -1 or similar convention to indicate 'not set' / use Ollama's internal default
# Note: Ollama API expects integers for top_k, floats for top_p
OLLAMA_TOP_K = int(os.getenv("OLLAMA_TOP_K", -1))  # -1 indicates not set by us
OLLAMA_TOP_P = float(os.getenv("OLLAMA_TOP_P", -1.0))  # -1.0 indicates not set by us


# --- Application Settings ---
DEFAULT_ENCODING = "utf-8"
MAX_PAPER_LENGTH_WARN_THRESHOLD = int(
    os.getenv("MAX_PAPER_LENGTH_WARN_THRESHOLD", 15000)
)
