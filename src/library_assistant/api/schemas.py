"""Pydantic schemas: input validation at the API boundary (Session 3)."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    provider: str


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class CitationOut(BaseModel):
    document_name: str
    page: int | None = None
    section: str | None = None
    chunk_index: int


class AskResponse(BaseModel):
    answer: str
    citations: list[CitationOut]


class ChunkOut(BaseModel):
    chunk_index: int
    text: str
    page: int | None = None
    section: str | None = None


class DocumentOut(BaseModel):
    id: str
    original_filename: str
    stored_filename: str
    size_bytes: int
    chunk_count: int
    chunks: list[ChunkOut] = []


class DocumentListResponse(BaseModel):
    documents: list[DocumentOut]


class ReservationRequest(BaseModel):
    book_title: str = Field(min_length=2, max_length=200)
    student_name: str = Field(min_length=2, max_length=100)
    student_id: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9-]+$")


class ReservationOut(BaseModel):
    reservation_id: str
    book_title: str
    student_name: str
    student_id: str
    status: str
