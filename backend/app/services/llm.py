"""LLM provider interface and Gemini integration via google-genai SDK."""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Exception raised when an LLM provider call fails or times out."""

    pass


class LLMProvider(ABC):
    """Abstract interface for pluggable LLM backends."""

    @abstractmethod
    async def generate_reply(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.85,
        top_p: float = 0.95,
    ) -> str:
        """Generate text reply from prompt."""
        pass

    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Check if provider credentials and client are configured."""
        pass


class GeminiProvider(LLMProvider):
    """Google Gemini LLM provider using the google-genai SDK."""

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.gemini_api_key
        self.model = model if model is not None else settings.gemini_model
        self._client: Any | None = None

        if self.api_key:
            try:
                from google import genai

                self._client = genai.Client(api_key=self.api_key)
            except Exception as exc:
                logger.warning("Failed to initialize google-genai Client: %s", exc)
                self._client = None

    @property
    def is_available(self) -> bool:
        """Check if Gemini client is successfully initialized with an API key."""
        return bool(self.api_key and self._client is not None)

    async def generate_reply(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.85,
        top_p: float = 0.95,
    ) -> str:
        """Generate response via Gemini with 10-second timeout and error fallback."""
        if not self.is_available:
            raise LLMError("GEMINI_API_KEY is not configured or client is unavailable.")

        config_dict: dict[str, Any] = {
            "temperature": temperature,
            "top_p": top_p,
        }
        if system_instruction:
            config_dict["system_instruction"] = system_instruction

        def _call_api() -> str:
            from google.genai import types

            if self._client is None:
                raise LLMError("Gemini client is not initialized.")

            config = types.GenerateContentConfig(**config_dict)
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
            if not response or not response.text:
                raise LLMError("Empty response received from Gemini API.")
            return str(response.text)

        try:
            # 10 second timeout per SPEC
            reply = await asyncio.wait_for(asyncio.to_thread(_call_api), timeout=10.0)
            return reply.strip()
        except TimeoutError as exc:
            logger.warning("Gemini API call timed out after 10s: %s", exc)
            raise LLMError("Gemini call timed out after 10 seconds.") from exc
        except Exception as exc:
            logger.warning("Gemini API call failed: %s", exc)
            raise LLMError(f"Gemini API failure: {exc}") from exc


_global_llm_provider: LLMProvider | None = None


def get_llm_provider() -> LLMProvider:
    """Return the configured LLM provider instance."""
    global _global_llm_provider
    if _global_llm_provider is None:
        _global_llm_provider = GeminiProvider()
    return _global_llm_provider


def set_llm_provider(provider: LLMProvider | None) -> None:
    """Override the active LLM provider (useful for testing and dependency injection)."""
    global _global_llm_provider
    _global_llm_provider = provider
