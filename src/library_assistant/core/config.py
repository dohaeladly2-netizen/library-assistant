"""Settings, validated at startup with pydantic-settings (Session 2).

Values come from environment variables or a local .env file. If a value is
invalid (for example a negative timeout) the app refuses to start instead of
failing later in the middle of a request.
"""

from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "University Library Assistant"
    environment: str = "development"

    # Empty / missing key -> the mock provider is used, so the app runs offline.
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4o-mini"

    # One timeout for the one LLM provider. No other timeouts hide elsewhere.
    llm_timeout_seconds: float = Field(default=30.0, gt=0, le=120)

    # Document upload limits (Session 4).
    max_upload_bytes: int = Field(default=2_000_000, gt=0)
    upload_dir: Path = Path("data/uploads")
    chunk_size: int = Field(default=800, gt=0)
    chunk_overlap: int = Field(default=120, ge=0)

    @model_validator(mode="after")
    def _overlap_must_be_smaller_than_chunk(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self

    @property
    def has_openai_key(self) -> bool:
        return bool(
            self.openai_api_key
            and self.openai_api_key.get_secret_value().strip()
        )
