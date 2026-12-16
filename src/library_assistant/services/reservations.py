"""Reservation service: the real action an LLM cannot do by itself.

A reservation is validated against the known catalog, stored, and given a
real id (RES-XXXXXXXX) that can be fetched again with GET.
"""

import uuid
from dataclasses import dataclass

from library_assistant.core.errors import NotFoundError
from library_assistant.core.logging import get_logger

log = get_logger(__name__)

# Titles from sample_documents/catalog.md (synthetic demo catalog).
KNOWN_BOOKS = [
    "Introduction to Algorithms",
    "Clean Code",
    "Artificial Intelligence: A Modern Approach",
    "Operating Systems Concepts",
    "مقدمة في قواعد البيانات",
    "Database System Concepts",
    "Discrete Mathematics and Its Applications",
    "Linear Algebra Done Right",
]


@dataclass
class Reservation:
    reservation_id: str
    book_title: str
    student_name: str
    student_id: str
    status: str = "reserved"


class ReservationService:
    def __init__(self) -> None:
        self._reservations: dict[str, Reservation] = {}

    def create(
        self, book_title: str, student_name: str, student_id: str
    ) -> Reservation:
        canonical = self._find_book(book_title)
        if canonical is None:
            raise NotFoundError(
                "This book title is not in the library catalog.",
                {"book_title": book_title, "known_books": KNOWN_BOOKS},
            )
        reservation = Reservation(
            reservation_id=f"RES-{uuid.uuid4().hex[:8].upper()}",
            book_title=canonical,
            student_name=student_name.strip(),
            student_id=student_id.strip(),
        )
        self._reservations[reservation.reservation_id] = reservation
        log.info(
            "reservation_created",
            reservation_id=reservation.reservation_id,
            book_title=canonical,
        )
        return reservation

    def get(self, reservation_id: str) -> Reservation:
        reservation = self._reservations.get(reservation_id)
        if reservation is None:
            raise NotFoundError(
                "Reservation not found.", {"reservation_id": reservation_id}
            )
        return reservation

    @staticmethod
    def _find_book(title: str) -> str | None:
        wanted = title.strip().lower()
        for known in KNOWN_BOOKS:
            if wanted == known.lower() or wanted in known.lower():
                return known
        return None
