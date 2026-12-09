import os

from functools import lru_cache

from sqlalchemy import create_engine

from app.config import settings
from app.db.connection import engine


READER_USERNAME = "querymind_reader"


def get_reader_password() -> str:

    # Explicit environment variables take priority.

    password = os.getenv(
        "QUERYMIND_READER_PASSWORD"
    )

    # Fall back to the application settings.

    if password is None:

        configured_password = (
            settings.QUERYMIND_READER_PASSWORD
        )

        if configured_password is not None:

            password = (
                configured_password.get_secret_value()
            )

    # Reject missing or empty credentials.

    if not password or not password.strip():

        raise RuntimeError(
            "Reader database password is missing."
        )

    return password


@lru_cache(maxsize=1)
def get_reader_engine():

    password = get_reader_password()

    reader_url = engine.url.set(
        username=READER_USERNAME,
        password=password
    )

    return create_engine(
        reader_url,
        pool_size=5,
        max_overflow=5,
        pool_pre_ping=True,
        pool_timeout=5,
        connect_args={
            "connect_timeout": 5
        },
        hide_parameters=True
    )
