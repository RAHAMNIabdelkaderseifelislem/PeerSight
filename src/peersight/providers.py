"""
LLM providers. Each provider turns a prompt into text.

Providers:
  ollama  Local Ollama server (default). Uses OLLAMA_API_URL and OLLAMA_MODEL.
  openai  Any OpenAI-compatible /chat/completions API. Uses PEERSIGHT_OPENAI_BASE_URL,
          PEERSIGHT_API_KEY (or OPENAI_API_KEY) and PEERSIGHT_MODEL (or --model).
  anthropic  Anthropic Messages API. Uses ANTHROPIC_API_KEY and PEERSIGHT_MODEL (or --model).

API keys are read from the environment and are never logged.
"""

import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple, Type

import requests

from . import config, llm_client

logger = logging.getLogger(__name__)


class ProviderError(Exception):
    """Raised when a provider cannot produce text. Carries the HTTP status if known."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class Provider(ABC):
    name = "base"
    # True when generate() constrains the output to json_schema.
    supports_json_schema = False
    # Token counts from the last call, when the provider reports them.
    last_usage: Optional[Dict[str, int]] = None

    @abstractmethod
    def generate(
        self,
        prompt: str,
        *,
        model: str,
        temperature: Optional[float] = None,
        top_k: Optional[int] = None,
        top_p: Optional[float] = None,
        timeout: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Returns the model's text. Raises ProviderError on failure."""


class OllamaProvider(Provider):
    name = "ollama"
    supports_json_schema = True

    def __init__(self, api_url: Optional[str] = None):
        self.api_url = api_url

    def generate(
        self,
        prompt: str,
        *,
        model: str,
        temperature: Optional[float] = None,
        top_k: Optional[int] = None,
        top_p: Optional[float] = None,
        timeout: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> str:
        extra: Dict[str, Any] = {}
        if json_schema is not None:
            extra["json_schema"] = json_schema
        text = llm_client.query_ollama(
            prompt=prompt,
            model=model,
            api_url=self.api_url,
            temperature=temperature,
            top_k=top_k,
            top_p=top_p,
            timeout=timeout,
            **extra,
        )
        if text is None:
            raise ProviderError(
                "Ollama request failed; see the log above for the status."
            )
        return text


# Token accounting for OpenAI-compatible calls (v0.9). Entries are (monotonic time, total tokens).
# The per-minute pacing (PEERSIGHT_TPM_LIMIT) and the evaluation runner read these.
USAGE_LOG: List[Tuple[float, int]] = []
USAGE_TOTALS: Dict[str, int] = {"prompt": 0, "completion": 0, "total": 0}
RETRY_429_ATTEMPTS = 3
RETRY_WAIT_CAP_SECONDS = 120


def _record_usage(usage: Dict) -> None:
    prompt = int(usage.get("prompt_tokens", 0) or 0)
    completion = int(usage.get("completion_tokens", 0) or 0)
    total = int(usage.get("total_tokens", prompt + completion) or 0)
    USAGE_LOG.append((time.monotonic(), total))
    USAGE_TOTALS["prompt"] += prompt
    USAGE_TOTALS["completion"] += completion
    USAGE_TOTALS["total"] += total


def _pace(estimated_tokens: int) -> None:
    """Waits until one more request fits under PEERSIGHT_TPM_LIMIT (0 = no limit)."""
    limit = config.PEERSIGHT_TPM_LIMIT
    if not limit or estimated_tokens > limit:
        return
    while True:
        now = time.monotonic()
        recent = [(t, n) for t, n in USAGE_LOG if now - t < 60]
        if sum(n for _, n in recent) + estimated_tokens <= limit:
            return
        oldest = min(t for t, _ in recent)
        time.sleep(max(1.0, 60 - (now - oldest)))


def _retry_wait(response) -> float:
    try:
        return min(
            float(response.headers.get("retry-after", 30)), RETRY_WAIT_CAP_SECONDS
        )
    except (TypeError, ValueError, AttributeError):
        return 30.0


class OpenAICompatibleProvider(Provider):
    name = "openai"
    supports_json_schema = True

    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.base_url = (base_url or config.OPENAI_BASE_URL).rstrip("/")
        self.api_key = api_key if api_key is not None else config.API_KEY

    def generate(
        self,
        prompt: str,
        *,
        model: str,
        temperature: Optional[float] = None,
        top_k: Optional[int] = None,  # Not part of the OpenAI chat API; ignored
        top_p: Optional[float] = None,
        timeout: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> str:
        if not self.api_key:
            raise ProviderError(
                "No API key found. Set PEERSIGHT_API_KEY (or OPENAI_API_KEY) in the environment."
            )
        url = f"{self.base_url}/chat/completions"
        body: Dict[str, object] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": config.PEERSIGHT_MAX_TOKENS,
        }
        if temperature is not None:
            body["temperature"] = temperature
        if top_p is not None:
            body["top_p"] = top_p
        if json_schema is not None:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "peersight_review",
                    "schema": json_schema,
                    "strict": True,
                },
            }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        estimate = len(prompt) // 4 + 1500  # rough: prompt tokens plus a typical reply
        try:
            for attempt in range(RETRY_429_ATTEMPTS + 1):
                _pace(estimate)
                response = requests.post(
                    url,
                    headers=headers,
                    data=json.dumps(body),
                    timeout=timeout or config.OLLAMA_TIMEOUT,
                )
                if response.status_code == 429 and attempt < RETRY_429_ATTEMPTS:
                    wait = _retry_wait(response)
                    logger.warning(
                        f"Rate limited (HTTP 429); waiting {wait:.0f}s before retry."
                    )
                    time.sleep(wait)
                    continue
                break
            response.raise_for_status()
            data = response.json()
            usage = data.get("usage")
            if isinstance(usage, dict):
                _record_usage(usage)
                self.last_usage = {
                    "prompt_tokens": int(usage.get("prompt_tokens", 0) or 0),
                    "completion_tokens": int(usage.get("completion_tokens", 0) or 0),
                }
            return str(data["choices"][0]["message"]["content"]).strip()
        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else None
            if status == 400 and json_schema is not None:
                # Some OpenAI-compatible servers reject response_format. Retry as plain text.
                logger.warning(
                    "Provider rejected JSON schema output; retrying as plain text."
                )
                return self.generate(
                    prompt,
                    model=model,
                    temperature=temperature,
                    top_k=top_k,
                    top_p=top_p,
                    timeout=timeout,
                    json_schema=None,
                )
            raise ProviderError(
                f"HTTP {status} from {self.base_url}. Check the API key, model name and quota.",
                status_code=status,
            ) from e
        except requests.exceptions.RequestException as e:
            raise ProviderError(f"Request to {self.base_url} failed: {e}") from e
        except (KeyError, IndexError, TypeError, ValueError) as e:
            raise ProviderError("Unexpected response format from the provider.") from e


class AnthropicProvider(Provider):
    """Anthropic Messages API (cloud). Uses ANTHROPIC_API_KEY and PEERSIGHT_MODEL."""

    name = "anthropic"
    API_VERSION = "2023-06-01"

    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.base_url = (base_url or config.ANTHROPIC_BASE_URL).rstrip("/")
        self.api_key = api_key if api_key is not None else config.ANTHROPIC_API_KEY

    def generate(
        self,
        prompt: str,
        *,
        model: str,
        temperature: Optional[float] = None,
        top_k: Optional[
            int
        ] = None,  # Not sent: newer models reject mixing sampling options
        top_p: Optional[float] = None,
        timeout: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,  # not supported; ignored
    ) -> str:
        if not self.api_key:
            raise ProviderError(
                "No API key found. Set ANTHROPIC_API_KEY (or PEERSIGHT_API_KEY) in the environment."
            )
        url = f"{self.base_url}/messages"
        body: Dict[str, object] = {
            "model": model,
            "max_tokens": config.PEERSIGHT_MAX_TOKENS,
            "messages": [{"role": "user", "content": prompt}],
        }
        if temperature is not None:
            body["temperature"] = temperature
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": self.API_VERSION,
            "content-type": "application/json",
        }
        try:
            response = requests.post(
                url,
                headers=headers,
                data=json.dumps(body),
                timeout=timeout or config.OLLAMA_TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()
            parts = [
                block.get("text", "")
                for block in data["content"]
                if block.get("type") == "text"
            ]
            text = "".join(parts).strip()
            if not text:
                raise ProviderError("The provider returned no text.")
            usage = data.get("usage")
            if isinstance(usage, dict):
                self.last_usage = {
                    "prompt_tokens": int(usage.get("input_tokens", 0) or 0),
                    "completion_tokens": int(usage.get("output_tokens", 0) or 0),
                }
            return text
        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else None
            raise ProviderError(
                f"HTTP {status} from {self.base_url}. Check the API key, model name and quota.",
                status_code=status,
            ) from e
        except requests.exceptions.RequestException as e:
            raise ProviderError(f"Request to {self.base_url} failed: {e}") from e
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
            raise ProviderError("Unexpected response format from the provider.") from e


PROVIDERS: Dict[str, Type[Provider]] = {
    OllamaProvider.name: OllamaProvider,
    OpenAICompatibleProvider.name: OpenAICompatibleProvider,
    AnthropicProvider.name: AnthropicProvider,
}


def get_provider(name: Optional[str] = None, api_url: Optional[str] = None) -> Provider:
    """Returns a provider instance for name (default: config.LLM_PROVIDER)."""
    key = (name or config.LLM_PROVIDER).lower()
    if key not in PROVIDERS:
        raise ProviderError(
            f"Unknown provider '{key}'. Choose one of: {', '.join(sorted(PROVIDERS))}."
        )
    if key == OllamaProvider.name:
        return OllamaProvider(api_url=api_url)
    return PROVIDERS[key]()


def generate(
    prompt: str,
    *,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_url: Optional[str] = None,
    temperature: Optional[float] = None,
    top_k: Optional[int] = None,
    top_p: Optional[float] = None,
    timeout: Optional[int] = None,
    json_schema: Optional[Dict[str, Any]] = None,
    trace: Optional[Any] = None,
    purpose: str = "generate",
) -> Optional[str]:
    """
    Generates text with the selected provider. Returns None on failure
    (the reason is logged), matching the behaviour the agents expect.

    json_schema asks the provider to constrain its output. It is ignored by
    providers without support (see Provider.supports_json_schema), and the
    caller must validate the result. trace, when given, receives one event
    for this call (latency, success, and tokens when reported).
    """
    try:
        selected = get_provider(provider, api_url=api_url)
        if model is None:
            model = (
                config.OLLAMA_MODEL
                if selected.name == "ollama"
                else config.PEERSIGHT_MODEL
            )
        if not model:
            raise ProviderError(
                "No model set for this provider. Pass --model or set PEERSIGHT_MODEL."
            )
        extra: Dict[str, Any] = {}
        if json_schema is not None and selected.supports_json_schema:
            extra["json_schema"] = json_schema
        if trace is None:
            return selected.generate(
                prompt,
                model=model,
                temperature=temperature,
                top_k=top_k,
                top_p=top_p,
                timeout=timeout,
                **extra,
            )
        with trace.timed("model", f"{selected.name}:{model}") as info:
            info["detail"] = purpose
            text = selected.generate(
                prompt,
                model=model,
                temperature=temperature,
                top_k=top_k,
                top_p=top_p,
                timeout=timeout,
                **extra,
            )
            usage = selected.last_usage or {}
            info["prompt_tokens"] = usage.get("prompt_tokens")
            info["completion_tokens"] = usage.get("completion_tokens")
            info["ok"] = True
            return text
    except ProviderError as e:
        logger.error(str(e))
        return None
