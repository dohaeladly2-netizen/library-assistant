"""Ask service: retrieve chunks, build the prompt, call the provider.

Answers are grounded in retrieved chunks and returned with citations.
With no matching chunks the assistant says so instead of inventing facts.
"""

from dataclasses import dataclass

from library_assistant.core.logging import get_logger
from library_assistant.prompts.templates import SYSTEM_PROMPT, build_ask_prompt
from library_assistant.providers.base import LLMProvider
from library_assistant.services.chunking import Chunk
from library_assistant.services.documents import DocumentService

log = get_logger(__name__)

NOT_FOUND_ANSWER = (
    "I could not find this information in the library documents. "
    "Please ask at the front desk. "
    "(لم أجد هذه المعلومة في مستندات المكتبة، اسأل في مكتب الاستقبال.)"
)


@dataclass
class Citation:
    document_name: str
    page: int | None
    section: str | None
    chunk_index: int


@dataclass
class AskResult:
    answer: str
    citations: list[Citation]


class AskService:
    def __init__(self, documents: DocumentService, provider: LLMProvider) -> None:
        self._documents = documents
        self._provider = provider

    def ask(self, question: str) -> AskResult:
        chunks = self._documents.search(question)
        log.info("ask_received", question_length=len(question), chunks=len(chunks))
        if not chunks:
            return AskResult(answer=NOT_FOUND_ANSWER, citations=[])

        context_blocks = [self._format_chunk(chunk) for chunk in chunks]
        prompt = build_ask_prompt(question, context_blocks)
        answer = self._provider.complete(SYSTEM_PROMPT, prompt)
        citations = [
            Citation(
                document_name=chunk.document_name,
                page=chunk.page,
                section=chunk.section,
                chunk_index=chunk.chunk_index,
            )
            for chunk in chunks
        ]
        return AskResult(answer=answer, citations=citations)

    @staticmethod
    def _format_chunk(chunk: Chunk) -> str:
        location = chunk.document_name
        if chunk.page is not None:
            location += f", page {chunk.page}"
        if chunk.section:
            location += f", section: {chunk.section}"
        return f"[source: {location}]\n{chunk.text}"
