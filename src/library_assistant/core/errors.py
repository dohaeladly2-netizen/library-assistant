"""Application errors (Session 3).

Services raise these plain Python errors. They know nothing about HTTP.
Exactly one file (api/error_handlers.py) converts them to HTTP responses
with the unified shape: {"error": {"code", "message", "details"}}.
"""


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ValidationAppError(AppError):
    status_code = 400
    code = "validation_error"


class UnsupportedDocumentError(AppError):
    status_code = 415
    code = "unsupported_document_type"


class DocumentTooLargeError(AppError):
    status_code = 413
    code = "document_too_large"


class UnreadableDocumentError(AppError):
    status_code = 400
    code = "unreadable_document"
