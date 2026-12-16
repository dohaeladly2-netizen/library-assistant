"""One loader per format (Session 4), preserving page / section.

- PDF: one segment per page, page number kept (pypdf).
- Markdown: split by headings, heading text kept as the section.
- Text: split by blank-line blocks; a short first line of a block that
  looks like a heading becomes the section for following blocks.
"""

import io
import re

from pypdf import PdfReader

from library_assistant.core.errors import UnreadableDocumentError
from library_assistant.services.chunking import Segment


def load_pdf(data: bytes) -> list[Segment]:
    try:
        reader = PdfReader(io.BytesIO(data))
        segments = [
            Segment(text=page.extract_text() or "", page=index + 1)
            for index, page in enumerate(reader.pages)
        ]
    except Exception as exc:  # corrupt PDF that still starts with %PDF-
        raise UnreadableDocumentError(
            "The PDF file could not be read.", {"reason": str(exc)}
        ) from exc
    if not any(s.text.strip() for s in segments):
        raise UnreadableDocumentError("The PDF contains no extractable text.")
    return segments


def load_markdown(text: str) -> list[Segment]:
    segments: list[Segment] = []
    section: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        joined = "\n".join(buffer).strip()
        if joined:
            segments.append(Segment(text=joined, section=section))
        buffer.clear()

    for line in text.splitlines():
        heading = re.match(r"^#{1,6}\s+(.*)$", line.strip())
        if heading:
            flush()
            section = heading.group(1).strip()
            buffer.append(line)
        else:
            buffer.append(line)
    flush()
    return segments


def load_text(text: str) -> list[Segment]:
    segments: list[Segment] = []
    section: str | None = None
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block:
            continue
        first_line = block.splitlines()[0].strip()
        # A short line with no sentence punctuation is probably a heading.
        if len(first_line) <= 60 and not first_line.endswith((".", "؟", "?", ":", "،")):
            section = first_line
        segments.append(Segment(text=block, section=section))
    return segments
