from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict
)


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):

    # ANALYTICAL DATABASE

    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str

    # READ-ONLY DATABASE SECURITY

    QUERYMIND_READER_PASSWORD: SecretStr | None = None

    # APPLICATION DATABASE

    APP_DB_HOST: str = "127.0.0.1"
    APP_DB_PORT: int = 5432
    APP_DB_NAME: str = "querymind_app_db"
    APP_DB_USER: str = "querymind_app_user"
    APP_DB_PASSWORD: SecretStr | None = None

    # AUTHENTICATION CONFIGURATION

    AUTH_COOKIE_SECURE: bool = True

    AUTH_ALLOWED_ORIGINS: list[str] = Field(
        default_factory=lambda: [
            "http://127.0.0.1:5173",
            "http://127.0.0.1:8000"
        ]
    )

    # OTP SECURITY

    OTP_SECRET_KEY: SecretStr | None = None

    # EMAIL DELIVERY CONFIGURATION

    EMAIL_PROVIDER: Literal["resend", "brevo"] = "resend"

    BREVO_API_KEY: SecretStr | None = None

    BREVO_SENDER_EMAIL: str = ""

    BREVO_SENDER_NAME: str = "QueryMind AI"

    RESEND_API_KEY: SecretStr | None = None

    EMAIL_FROM: str = (
        "QueryMind AI <onboarding@resend.dev>"
    )

    # NVIDIA LLM CONFIGURATION

    NVIDIA_API_KEY: SecretStr

    NVIDIA_BASE_URL: str = (
        "https://integrate.api.nvidia.com/v1"
    )

    NVIDIA_MODEL: str = (
        "nvidia/nemotron-3.5-lightning-30b-a3b"
    )

    # ENVIRONMENT CONFIGURATION

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True
    )


settings = Settings()
