"""Concrete LLM provider backed by Vultr Serverless Inference.

Vultr's Serverless Inference exposes an OpenAI-compatible chat.completions
endpoint, so the official `openai` SDK is reused as the HTTP client with its
`base_url` pointed at Vultr instead of OpenAI directly.
"""

from __future__ import annotations

import logging

from openai import OpenAI, OpenAIError

from backend.config import settings
from backend.llm.provider import LLMProvider
from backend.llm.retry import call_with_retry, is_transient_openai_error

logger = logging.getLogger(__name__)


class VultrProviderError(RuntimeError):
    """Raised when a call to Vultr Serverless Inference fails or returns nothing usable."""


class VultrProvider(LLMProvider):
    """Chat-completion provider that routes through Vultr Serverless Inference."""

    def __init__(self) -> None:
        if not settings.vultr_api_key:
            raise VultrProviderError(
                "VULTR_API_KEY is not set. Add it to your .env before using VultrProvider."
            )
        self._model = settings.reasoning_model
        self._client = OpenAI(
            api_key=settings.vultr_api_key,
            base_url=settings.vultr_base_url,
        )
        logger.info("VultrProvider ready (model=%s, base_url=%s)", self._model, settings.vultr_base_url)

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Send a system/user prompt pair to Vultr and return the reply text.

        Raises:
            VultrProviderError: If the request fails or the response has no content.
        """
        logger.info(
            "Vultr request: model=%s system_chars=%d user_chars=%d",
            self._model,
            len(system_prompt),
            len(user_prompt),
        )
        try:
            response = call_with_retry(
                lambda: self._client.chat.completions.create(
                    model=self._model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                ),
                is_retryable=is_transient_openai_error,
                label="Vultr chat completion",
            )
        except OpenAIError as exc:
            logger.error("Vultr request failed: %s", exc)
            raise VultrProviderError(f"Vultr chat completion request failed: {exc}") from exc

        if not response.choices:
            logger.error("Vultr response had no choices.")
            raise VultrProviderError("Vultr returned no completion choices.")

        content = response.choices[0].message.content
        if not content:
            logger.error("Vultr response had empty content.")
            raise VultrProviderError("Vultr returned an empty completion.")

        logger.info("Vultr response: %d chars", len(content))
        return content
