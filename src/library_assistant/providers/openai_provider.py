"""Real OpenAI provider, used only when OPENAI_API_KEY is set (Session 1+2).

One provider class, one timeout (from settings). The key comes from .env
through pydantic-settings and is never logged or committed.
"""

from openai import OpenAI

from library_assistant.core.config import Settings
from library_assistant.core.logging import get_logger

log = get_logger(__name__)


class OpenAIProvider:
    name = "openai"

    def __init__(self, settings: Settings) -> None:
        assert settings.openai_api_key is not None  # checked by the factory
        self._model = settings.openai_model
        self._client = OpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            timeout=settings.llm_timeout_seconds,
        )

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        log.info("openai_complete_start", model=self._model)
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""


def build_provider(settings: Settings):
    """Pick the provider once, at startup: real if a key exists, else mock."""
    if settings.has_openai_key:
        log.info("llm_provider_selected", provider="openai", model=settings.openai_model)
        return OpenAIProvider(settings)
    from library_assistant.providers.mock_provider import MockLLMProvider

    log.warning(
        "llm_provider_selected",
        provider="mock",
        reason="OPENAI_API_KEY is not set; answers are extractive and offline",
    )
    return MockLLMProvider()
