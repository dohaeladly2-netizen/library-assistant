"""Text cleaning + chunking: 800 characters, 120 overlap (Session 4)."""

import re
from dataclasses import dataclass


@dataclass
class Segment:
    """A piece of a loaded document, keeping where it came from."""

    text: str
    page: int | None = None
    section: str | None = None


@dataclass
class Chunk:
    text: str
    document_id: str
    document_name: str
    chunk_index: int
    page: int | None = None
    section: str | None = None


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_segment(
    segment: Segment,
    *,
    document_id: str,
    document_name: str,
    start_index: int,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[Chunk]:
    """Split one segment into overlapping chunks, keeping page/section."""
    text = clean_text(segment.text)
    if not text:
        return []
    step = chunk_size - chunk_overlap
    chunks: list[Chunk] = []
    for offset in range(0, len(text), step):
        piece = text[offset : offset + chunk_size].strip()
        if not piece:
            continue
        chunks.append(
            Chunk(
                text=piece,
                document_id=document_id,
                document_name=document_name,
                chunk_index=start_index + len(chunks),
                page=segment.page,
                section=segment.section,
            )
        )
        if offset + chunk_size >= len(text):
            break
    return chunks
