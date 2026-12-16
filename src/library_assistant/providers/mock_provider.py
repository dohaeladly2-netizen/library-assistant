"""Mock/fake LLM provider: the default when no OPENAI_API_KEY is set.

It is extractive, not generative: it picks the sentences from the retrieved
context that share words with the question. That keeps the whole app (and
the tests) working offline and deterministic, with zero cost, while the
real OpenAI provider is used automatically once a key exists.
"""

import re

from library_assistant.core.logging import get_logger

log = get_logger(__name__)

_WORD = re.compile(r"[0-9A-Za-z\u0600-\u06FF]+")


def _words(text: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(text) if len(w) > 2}


class MockLLMProvider:
    name = "mock"

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        context = ""
        question = user_prompt
        if "CONTEXT_START" in user_prompt and "CONTEXT_END" in user_prompt:
            context = user_prompt.split("CONTEXT_START", 1)[1].split(
                "CONTEXT_END", 1
            )[0]
        if "QUESTION:" in user_prompt:
            question = user_prompt.split("QUESTION:", 1)[1].strip()

        q_words = _words(question)
        sentences = re.split(r"(?<=[.!؟])\s+|\n+", context)
        scored = []
        for sentence in sentences:
            clean = sentence.strip(" -\t")
            if len(clean) < 15 or clean.startswith("[source:"):
                continue
            overlap = len(q_words & _words(clean))
            if overlap:
                scored.append((overlap, clean))
        scored.sort(key=lambda item: item[0], reverse=True)

        log.info("mock_llm_complete", matched_sentences=len(scored))
        if not scored:
            return (
                "I could not find this information in the library documents. "
                "Please ask at the front desk."
            )
        return " ".join(sentence for _, sentence in scored[:3])
