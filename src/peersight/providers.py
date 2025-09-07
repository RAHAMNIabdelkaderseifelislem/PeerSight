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
from abc import ABC, abstractmethod
from typing import Dict, Optional, Type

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
    ) -> str:
        """Returns the model's text. Raises ProviderError on failure."""


class OllamaProvider(Provider):
    name = "ollama"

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
    ) -> str:
        text = llm_client.query_ollama(
            prompt=prompt,
            model=model,
            api_url=self.api_url,
            temperature=temperature,
            top_k=top_k,
            top_p=top_p,
            timeout=timeout,
        )
        if text is None:
            raise ProviderError(
                "Ollama request failed; see the log above for the status."
            )
        return text


class OpenAICompatibleProvider(Provider):
    name = "openai"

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
    ) -> str:
        if not self.api_key:
            raise ProviderError(
                "No API key found. Set PEERSIGHT_API_KEY (or OPENAI_API_KEY) in the environment."
            )
        url = f"{self.base_url}/chat/completions"
        body: Dict[str, object] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        }
        if temperature is not None:
            body["temperature"] = temperature
        if top_p is not None:
            body["top_p"] = top_p
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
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
            return str(data["choices"][0]["message"]["content"]).strip()
        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else None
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
) -> Optional[str]:
    """
    Generates text with the selected provider. Returns None on failure
    (the reason is logged), matching the behaviour the agents expect.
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
        return selected.generate(
            prompt,
            model=model,
            temperature=temperature,
            top_k=top_k,
            top_p=top_p,
            timeout=timeout,
        )
    except ProviderError as e:
        logger.error(str(e))
        return None
