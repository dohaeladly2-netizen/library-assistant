# API Contract — University Library Assistant (Session 3)

Base URL (local): `http://127.0.0.1:8000` — interactive docs at `/docs`.

Every error response, from every endpoint, has the same unified shape:

```json
{"error": {"code": "not_found", "message": "Reservation not found.", "details": {}}}
```

## Contract table

| Endpoint | Method | Request | Success | Error status codes |
| --- | --- | --- | --- | --- |
| `/health` | GET | — | `200` `{"status": "ok", "provider": "mock"\|"openai"}` | — |
| `/documents` | POST | multipart form, field `file` (.txt/.md/.pdf, ≤ `MAX_UPLOAD_BYTES`) | `201` document metadata + chunks (text, page/section) | `400` empty/unreadable document · `413` file too large · `415` extension not allowed or content does not match extension (magic bytes) · `422` missing file field |
| `/documents` | GET | — | `200` `{"documents": [...]}` | — |
| `/ask` | POST | JSON `{"question": "..."}` (3–500 chars) | `200` `{"answer": "...", "citations": [{"document_name", "page", "section", "chunk_index"}]}` — also `200` with a "not found" answer and empty citations when no document matches | `422` invalid body (missing/short/long question) |
| `/reservations` | POST | JSON `{"book_title", "student_name", "student_id"}` | `201` `{"reservation_id": "RES-XXXXXXXX", "book_title", "student_name", "student_id", "status": "reserved"}` | `404` book title not in the catalog · `422` invalid body |
| `/reservations/{reservation_id}` | GET | — | `200` the reservation | `404` reservation id not found |
| any other path | any | — | — | `404` unified error shape |
| any endpoint | any | — | — | `500` unexpected internal error, unified shape, no stack trace leaked |

## Error codes

| HTTP | `error.code` | Meaning |
| --- | --- | --- |
| 400 | `unreadable_document` | File is empty, not valid UTF-8 text, or a PDF with no extractable text |
| 404 | `not_found` | Reservation id or book title does not exist |
| 413 | `document_too_large` | Upload exceeds `MAX_UPLOAD_BYTES` |
| 415 | `unsupported_document_type` | Extension not in {txt, md, pdf}, or magic bytes don't match the extension |
| 422 | `validation_error` | Request body/form failed pydantic validation; `details.errors` lists the fields |
| 500 | `internal_error` | Unexpected failure |

## Examples

```bash
curl http://127.0.0.1:8000/health

curl -F "file=@sample_documents/library-policies.txt" \
  http://127.0.0.1:8000/documents

curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the library opening hours on Saturday?"}'

curl -X POST http://127.0.0.1:8000/reservations \
  -H "Content-Type: application/json" \
  -d '{"book_title": "Clean Code", "student_name": "Doha", "student_id": "20240123"}'

curl http://127.0.0.1:8000/reservations/RES-XXXXXXXX
```
