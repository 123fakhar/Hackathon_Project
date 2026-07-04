"""Abstract LLM provider interface.

Every reasoning stage in the agent (planner, evaluator, decision) talks to
this interface only, never to a concrete SDK directly. This is what lets
`config.LLMProvider` switch between Vultr Serverless Inference and a local
Gemma model without changing any agent code.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Base class for a chat-completion backend used by the agent."""

    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Send a system/user prompt pair and return the raw text completion.

        Args:
            system_prompt: Instructions/context establishing the model's role.
            user_prompt: The specific request for this call (e.g. the
                planner, evaluator, or decision prompt for the current step).

        Returns:
            The raw text response from the model. Callers are responsible
            for parsing/validating this (e.g. as JSON) since providers only
            guarantee text output here.
        """
        raise NotImplementedError
