"""Depends wiring: routes receive the services built once in the lifespan."""

from dataclasses import dataclass

from fastapi import Request

from library_assistant.providers.base import LLMProvider
from library_assistant.services.ask import AskService
from library_assistant.services.documents import DocumentService
from library_assistant.services.reservations import ReservationService


@dataclass
class Services:
    provider: LLMProvider
    documents: DocumentService
    ask: AskService
    reservations: ReservationService


def get_services(request: Request) -> Services:
    return request.app.state.services
