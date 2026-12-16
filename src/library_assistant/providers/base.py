"""The one LLM provider interface (Session 2).

Services depend on this small interface, never on OpenAI directly, so the
real provider and the offline mock are interchangeable.
"""

from typing import Protocol


class LLMProvider(Protocol):
    name: str

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Return the model's answer text for one prompt."""
        ...
