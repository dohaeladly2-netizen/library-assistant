"""Prompt templates for the library assistant."""

SYSTEM_PROMPT = (
    "You are the university library assistant. Answer ONLY from the provided "
    "library document context. If the context does not contain the answer, "
    "say you could not find it in the library documents and suggest asking "
    "at the front desk. Never invent opening hours, fines, or catalog data. "
    "Answer in the same language as the question (Arabic or English), briefly."
)


def build_ask_prompt(question: str, context_blocks: list[str]) -> str:
    context = "\n\n".join(context_blocks) if context_blocks else "(no documents)"
    return (
        "CONTEXT_START\n"
        f"{context}\n"
        "CONTEXT_END\n\n"
        f"QUESTION: {question}\n\n"
        "Answer from the context only."
    )
