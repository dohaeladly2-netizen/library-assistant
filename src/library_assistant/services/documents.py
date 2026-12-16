"""Document upload service (Session 4): safe upload + retrieval index.

Safety rules, in order:
1. Extension allowlist: only .txt / .md / .pdf.
2. Size limit: read at most limit+1 bytes; bigger -> 413.
3. Magic-byte sniffing: the first bytes must match the extension
   (PDF must start with %PDF-; text must decode as UTF-8 and must not
   start with a known binary signature). A renamed file is rejected.
4. Random disk name (uuid) — the user's filename never touches the disk,
   so path traversal through a crafted name is impossible.
Then: loader per format -> clean -> chunk 800/120 -> in-memory index.
"""

import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from library_assistant.core.config import Settings
from library_assistant.core.errors import (
    DocumentTooLargeError,
    UnreadableDocumentError,
    UnsupportedDocumentError,
)
from library_assistant.core.logging import get_logger
from library_assistant.services import loaders
from library_assistant.services.chunking import Chunk, chunk_segment

log = get_logger(__name__)

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}
_BINARY_SIGNATURES = (
    b"\x89PNG",  # PNG
    b"\xff\xd8\xff",  # JPEG
    b"PK\x03\x04",  # ZIP / docx / xlsx
    b"%PDF-",  # PDF (wrong when the extension says text)
    b"\x7fELF",  # Linux executable
    b"MZ",  # Windows executable
    b"GIF8",  # GIF
)
_WORD = re.compile(r"[0-9A-Za-z\u0600-\u06FF]+")


@dataclass
class StoredDocument:
    id: str
    original_filename: str
    stored_filename: str
    size_bytes: int
    chunks: list[Chunk] = field(default_factory=list)


class DocumentService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._documents: dict[str, StoredDocument] = {}

    @property
    def max_upload_bytes(self) -> int:
        return self._settings.max_upload_bytes

    # -- upload ---------------------------------------------------------
    def add_document(self, filename: str, data: bytes) -> StoredDocument:
        extension = Path(filename or "").suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise UnsupportedDocumentError(
                "Only .txt, .md and .pdf files are allowed.",
                {"filename": filename, "allowed": sorted(ALLOWED_EXTENSIONS)},
            )
        if len(data) > self._settings.max_upload_bytes:
            raise DocumentTooLargeError(
                "The uploaded file is too large.",
                {
                    "size_bytes": len(data),
                    "max_upload_bytes": self._settings.max_upload_bytes,
                },
            )
        if not data:
            raise UnreadableDocumentError("The uploaded file is empty.")

        self._sniff(extension, data)
        segments = self._load(extension, data)

        document_id = uuid.uuid4().hex
        stored_filename = f"{uuid.uuid4().hex}{extension}"  # random disk name
        upload_dir = self._settings.upload_dir
        upload_dir.mkdir(parents=True, exist_ok=True)
        (upload_dir / stored_filename).write_bytes(data)

        chunks: list[Chunk] = []
        for segment in segments:
            chunks.extend(
                chunk_segment(
                    segment,
                    document_id=document_id,
                    document_name=Path(filename).name,
                    start_index=len(chunks),
                    chunk_size=self._settings.chunk_size,
                    chunk_overlap=self._settings.chunk_overlap,
                )
            )
        if not chunks:
            raise UnreadableDocumentError("No readable text was found in the file.")

        document = StoredDocument(
            id=document_id,
            original_filename=Path(filename).name,
            stored_filename=stored_filename,
            size_bytes=len(data),
            chunks=chunks,
        )
        self._documents[document_id] = document
        log.info(
            "document_added",
            document_id=document_id,
            filename=document.original_filename,
            size_bytes=len(data),
            chunk_count=len(chunks),
        )
        return document

    @staticmethod
    def _sniff(extension: str, data: bytes) -> None:
        head = data[:8192]
        if extension == ".pdf":
            if not data.startswith(b"%PDF-"):
                raise UnsupportedDocumentError(
                    "File content does not match the .pdf extension "
                    "(missing %PDF- magic bytes)."
                )
            return
        # .txt / .md must really be text.
        if head.startswith(_BINARY_SIGNATURES) or b"\x00" in head:
            raise UnsupportedDocumentError(
                "File content does not match its text extension "
                "(binary magic bytes detected)."
            )
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise UnsupportedDocumentError(
                "Text files must be UTF-8 encoded."
            ) from exc

    @staticmethod
    def _load(extension: str, data: bytes):
        if extension == ".pdf":
            return loaders.load_pdf(data)
        text = data.decode("utf-8")
        if extension == ".md":
            return loaders.load_markdown(text)
        return loaders.load_text(text)

    # -- retrieval ------------------------------------------------------
    def list_documents(self) -> list[StoredDocument]:
        return list(self._documents.values())

    def search(self, question: str, top_k: int = 4) -> list[Chunk]:
        """Simple keyword retrieval: score chunks by shared words."""
        q_words = {w.lower() for w in _WORD.findall(question) if len(w) > 2}
        if not q_words:
            return []
        scored: list[tuple[int, Chunk]] = []
        for document in self._documents.values():
            for chunk in document.chunks:
                c_words = {w.lower() for w in _WORD.findall(chunk.text)}
                score = len(q_words & c_words)
                if score:
                    scored.append((score, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [chunk for _, chunk in scored[:top_k]]
