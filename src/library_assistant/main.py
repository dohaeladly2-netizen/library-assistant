"""App entry point.

Settings are validated at startup; services are built ONCE in the lifespan
and shared by every request through Depends (Session 3).

Run:  uv run fastapi dev src/library_assistant/main.py
Works with no API key: the mock provider is the default (see README).
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from library_assistant.api.dependencies import Services
from library_assistant.api.error_handlers import register_error_handlers
from library_assistant.api.routes import router
from library_assistant.core.config import Settings
from library_assistant.core.logging import configure_logging, get_logger
from library_assistant.providers.openai_provider import build_provider
from library_assistant.services.ask import AskService
from library_assistant.services.documents import DocumentService
from library_assistant.services.reservations import ReservationService

log = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()  # validated here, at startup

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        configure_logging()
        provider = build_provider(settings)
        documents = DocumentService(settings)
        app.state.services = Services(
            provider=provider,
            documents=documents,
            ask=AskService(documents, provider),
            reservations=ReservationService(),
        )
        log.info("app_started", app=settings.app_name, provider=provider.name)
        yield
        log.info("app_stopped")

    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    register_error_handlers(app)
    app.include_router(router)
    return app


app = create_app()
