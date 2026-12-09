import hashlib
import hmac
import logging

from sqlalchemy.exc import SQLAlchemyError

from app.db.app_connection import get_app_engine

from app.repositories.rate_limit_repository import (
    consume_rate_limit
)

from app.security.otp_key import get_otp_secret_key


logger = logging.getLogger(__name__)


class RateLimitExceededError(RuntimeError):
    pass


class RateLimitUnavailableError(RuntimeError):
    pass


def hash_rate_limit_subject(
    scope: str,
    subject: str
) -> str:

    secret_key = get_otp_secret_key()

    message = (
        f"querymind:rate-limit:v1:"
        f"{scope}:{subject}"
    ).encode("utf-8")

    return hmac.new(
        secret_key,
        message,
        hashlib.sha256
    ).hexdigest()


def enforce_rate_limit(
    scope: str,
    subject: str,
    max_requests: int,
    window_seconds: int
) -> None:

    if (
        not isinstance(scope, str)
        or not scope
        or len(scope) > 64
        or not isinstance(subject, str)
        or not subject
        or max_requests < 1
        or window_seconds < 1
    ):

        raise ValueError(
            "Invalid rate limit configuration."
        )

    try:

        subject_hash = hash_rate_limit_subject(
            scope,
            subject
        )

        engine = get_app_engine()

        with engine.begin() as connection:

            allowed = consume_rate_limit(
                connection=connection,
                scope=scope,
                subject_hash=subject_hash,
                max_requests=max_requests,
                window_seconds=window_seconds
            )

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Rate limit check failed: %s",
            type(error).__name__
        )

        raise RateLimitUnavailableError(
            "Request validation is currently unavailable."
        ) from None

    if not allowed:

        raise RateLimitExceededError(
            "Too many requests. Please try again later."
        )
