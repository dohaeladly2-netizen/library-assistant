"""HTTP routes. Thin by design: validate, call a service, shape the reply."""

from fastapi import APIRouter, Depends, File, UploadFile

from library_assistant.api.dependencies import Services, get_services
from library_assistant.api.schemas import (
    AskRequest,
    AskResponse,
    ChunkOut,
    CitationOut,
    DocumentListResponse,
    DocumentOut,
    HealthResponse,
    ReservationOut,
    ReservationRequest,
)
from library_assistant.services.documents import StoredDocument

router = APIRouter()


def _document_out(document: StoredDocument, include_chunks: bool) -> DocumentOut:
    return DocumentOut(
        id=document.id,
        original_filename=document.original_filename,
        stored_filename=document.stored_filename,
        size_bytes=document.size_bytes,
        chunk_count=len(document.chunks),
        chunks=[
            ChunkOut(
                chunk_index=c.chunk_index, text=c.text, page=c.page, section=c.section
            )
            for c in document.chunks
        ]
        if include_chunks
        else [],
    )


@router.get("/health", response_model=HealthResponse)
def health(services: Services = Depends(get_services)) -> HealthResponse:
    return HealthResponse(status="ok", provider=services.provider.name)


@router.post("/documents", response_model=DocumentOut, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    services: Services = Depends(get_services),
) -> DocumentOut:
    # Read at most limit+1 bytes so an oversize upload is rejected by the
    # service without loading an unbounded file into memory.
    limit = services.documents.max_upload_bytes
    data = await file.read(limit + 1)
    document = services.documents.add_document(file.filename or "", data)
    return _document_out(document, include_chunks=True)


@router.get("/documents", response_model=DocumentListResponse)
def list_documents(
    services: Services = Depends(get_services),
) -> DocumentListResponse:
    return DocumentListResponse(
        documents=[
            _document_out(d, include_chunks=False)
            for d in services.documents.list_documents()
        ]
    )


@router.post("/ask", response_model=AskResponse)
def ask(
    body: AskRequest, services: Services = Depends(get_services)
) -> AskResponse:
    result = services.ask.ask(body.question)
    return AskResponse(
        answer=result.answer,
        citations=[
            CitationOut(
                document_name=c.document_name,
                page=c.page,
                section=c.section,
                chunk_index=c.chunk_index,
            )
            for c in result.citations
        ],
    )


@router.post("/reservations", response_model=ReservationOut, status_code=201)
def create_reservation(
    body: ReservationRequest, services: Services = Depends(get_services)
) -> ReservationOut:
    reservation = services.reservations.create(
        book_title=body.book_title,
        student_name=body.student_name,
        student_id=body.student_id,
    )
    return ReservationOut(**vars(reservation))


@router.get("/reservations/{reservation_id}", response_model=ReservationOut)
def get_reservation(
    reservation_id: str, services: Services = Depends(get_services)
) -> ReservationOut:
    return ReservationOut(**vars(services.reservations.get(reservation_id)))
