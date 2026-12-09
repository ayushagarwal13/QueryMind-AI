from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine

from app.config import settings


APP_DATABASE_NAME = "querymind_app_db"

APP_DATABASE_USER = "querymind_app_user"


# =========================================
# APPLICATION DATABASE CONFIGURATION
# =========================================

def validate_app_database_config() -> None:

    if settings.APP_DB_NAME != APP_DATABASE_NAME:

        raise RuntimeError(
            "Invalid application database name."
        )

    if settings.APP_DB_NAME == settings.DB_NAME:

        raise RuntimeError(
            "Application and analytical databases must be separate."
        )

    if settings.APP_DB_USER != APP_DATABASE_USER:

        raise RuntimeError(
            "Invalid application database user."
        )

    password = settings.APP_DB_PASSWORD

    if (
        password is None
        or not password.get_secret_value().strip()
    ):

        raise RuntimeError(
            "Application database password is missing."
        )


# =========================================
# APPLICATION DATABASE ENGINE
# =========================================

@lru_cache(maxsize=1)
def get_app_engine() -> Engine:

    validate_app_database_config()

    database_url = URL.create(

        drivername="postgresql+psycopg",

        username=settings.APP_DB_USER,

        password=(
            settings.APP_DB_PASSWORD.get_secret_value()
        ),

        host=settings.APP_DB_HOST,

        port=settings.APP_DB_PORT,

        database=settings.APP_DB_NAME

    )

    return create_engine(

        database_url,

        pool_size=5,

        max_overflow=5,

        pool_pre_ping=True,

        pool_timeout=5,

        pool_recycle=1800,

        connect_args={
            "connect_timeout": 5
        },

        hide_parameters=True

    )
