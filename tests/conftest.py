"""Shared test fixtures. Everything runs offline with the mock provider:
no OPENAI_API_KEY is needed (or wanted) to run the tests."""

import pytest
from fastapi.testclient import TestClient

from library_assistant.core.config import Settings
from library_assistant.main import create_app


@pytest.fixture()
def client(tmp_path):
    settings = Settings(
        openai_api_key=None,  # mock provider, fully offline
        upload_dir=tmp_path / "uploads",
        max_upload_bytes=4096,
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client
