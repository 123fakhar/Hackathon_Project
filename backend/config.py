"""Central configuration (env vars, Vultr credentials, constants).

Reasoning and retrieval are configured independently, since they're served by
different models with different jobs:

- Reasoning (planner/evaluator/decision) routes through a single
  `LLMProvider`, selectable at runtime via `LLM_PROVIDER`. This lets the agent
  fall back to a local Gemma model (e.g. served through Ollama or another
  OpenAI-compatible local endpoint) if Vultr is unavailable during
  development, while keeping Vultr as the default for the actual submission.
  Model choice for this side is `REASONING_MODEL`.
- Retrieval always goes through Vultr's VultronRetrieverCore reranking models
  (there is no local fallback for retrieval), configured via
  `VULTR_RETRIEVER_MODEL`. It needs `VULTR_API_KEY` regardless of which
  `LLM_PROVIDER` is active.
"""

from __future__ import annotations

import os
from enum import Enum
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

load_dotenv(dotenv_path=PROJECT_ROOT / ".env")


class LLMProvider(str, Enum):
    """Supported chat-completion providers for the agent's reasoning stages."""

    VULTR = "vultr"
    LOCAL_GEMMA = "local_gemma"


def _get_str(name: str, default: str) -> str:
    return os.getenv(name, default)


def _get_optional_str(name: str) -> str | None:
    return os.getenv(name) or None


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


class Settings:
    """Typed application settings, populated once from environment variables."""

    def __init__(self) -> None:
        provider_raw = _get_str("LLM_PROVIDER", LLMProvider.VULTR.value).lower()
        try:
            self.llm_provider: LLMProvider = LLMProvider(provider_raw)
        except ValueError as exc:
            valid = ", ".join(p.value for p in LLMProvider)
            raise RuntimeError(
                f"Invalid LLM_PROVIDER '{provider_raw}'. Must be one of: {valid}"
            ) from exc

        # Vultr Serverless Inference (OpenAI-compatible chat.completions + rerank API).
        self.vultr_api_key: str | None = _get_optional_str("VULTR_API_KEY")
        self.vultr_base_url: str = _get_str(
            "VULTR_BASE_URL", "https://api.vultrinference.com/v1"
        )
        # NOTE: Vultr silently substitutes a default model instead of erroring if an
        # invalid model id is requested, so these fallbacks must be verified against
        # GET /v1/models on the active account before relying on them.
        # Reasoning model — used by Planner, Evaluator, and DecisionMaker via VultrProvider.
        self.reasoning_model: str = _get_str("REASONING_MODEL", "MiniMaxAI/MiniMax-M2.7")
        # Retrieval model — a VultronRetrieverCore reranking model, used via POST
        # /v1/rerank. Not a chat model; never used through the LLMProvider interface.
        self.vultr_retriever_model: str = _get_str(
            "VULTR_RETRIEVER_MODEL", "vultr/VultronRetrieverCore-Qwen3.5-4.5B"
        )

        # Local Gemma fallback (any OpenAI-compatible local server, e.g. Ollama).
        self.local_gemma_base_url: str = _get_str(
            "LOCAL_GEMMA_BASE_URL", "http://localhost:11434/v1"
        )
        self.local_gemma_model: str = _get_str("LOCAL_GEMMA_MODEL", "gemma2:9b")
        self.local_gemma_api_key: str | None = _get_optional_str("LOCAL_GEMMA_API_KEY")

        # Agent / investigation behavior.
        self.max_investigation_steps: int = _get_int("MAX_INVESTIGATION_STEPS", 4)

        # Filesystem locations.
        self.data_dir: Path = Path(_get_str("DATA_DIR", str(PROJECT_ROOT / "data")))
        self.outputs_dir: Path = Path(
            _get_str("OUTPUTS_DIR", str(BACKEND_DIR / "outputs"))
        )

    def active_model(self) -> str:
        """Reasoning model name for the currently selected provider."""
        if self.llm_provider == LLMProvider.VULTR:
            return self.reasoning_model
        return self.local_gemma_model

    def validate_active_provider(self) -> None:
        """Raise a clear error if reasoning or retrieval config is missing what it needs."""
        if self.llm_provider == LLMProvider.VULTR and not self.vultr_api_key:
            raise RuntimeError(
                "LLM_PROVIDER is 'vultr' but VULTR_API_KEY is not set (check your .env)."
            )
        # Retrieval always goes through VultrRetriever on Vultr, regardless of
        # which LLM_PROVIDER is handling reasoning.
        if not self.vultr_api_key:
            raise RuntimeError(
                "VULTR_API_KEY is not set (check your .env) — required for VultrRetriever "
                "document retrieval even when LLM_PROVIDER is 'local_gemma'."
            )


settings = Settings()
