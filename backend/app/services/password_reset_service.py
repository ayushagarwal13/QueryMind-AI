import hmac
import logging

from uuid import uuid4
from sqlalchemy.exc import SQLAlchemyError

from app.db.app_connection import get_app_engine

from app.repositories.password_reset_repository import (
    get_locked_reset_account,
    replace_password
)

from app.repositories.verification_repository import (
    create_verification_challenge,
    get_verification_challenge,
    record_failed_attempt,
    consume_verification_challenge
)

from app.security.otp_security import (
    generate_otp,
    validate_otp,
    hash_otp
)

from app.security.otp_key import get_otp_secret_key
from app.security.password_security import hash_password

from app.services.email_service import (
    send_password_reset_email
)

from app.services.rate_limit_service import (
    enforce_rate_limit
)


logger = logging.getLogger(__name__)

PURPOSE = "password_reset"

MAX_ATTEMPTS = 5


class PasswordResetUnavailableError(RuntimeError):
    pass


def request_password_reset(email: str) -> None:

    try:

        secret_key = get_otp_secret_key()

        otp = generate_otp()

        challenge_id = uuid4()

        digest = hash_otp(
            otp,
            challenge_id,
            PURPOSE,
            secret_key
        )

        engine = get_app_engine()

        with engine.begin() as connection:

            account = get_locked_reset_account(
                connection,
                email
            )

            if account is None:
                return

            issued_id = create_verification_challenge(
                connection,
                challenge_id,
                account["id"],
                PURPOSE,
                digest
            )

            if issued_id is None:
                return

        enforce_rate_limit(
            scope="verification_send_global",
            subject="all_users",
            max_requests=80,
            window_seconds=86400
        )

        send_password_reset_email(
            recipient=account["email"],
            otp=otp,
            challenge_id=issued_id
        )

    except Exception as error:

        logger.warning(
            "Password recovery delivery failed: %s",
            type(error).__name__
        )


def complete_password_reset(
    email: str,
    otp: str,
    new_password: str
) -> bool:

    if not validate_otp(otp):
        return False

    try:

        secret_key = get_otp_secret_key()

        engine = get_app_engine()

        with engine.begin() as connection:

            account = get_locked_reset_account(
                connection,
                email
            )

            if account is None:
                return False

            challenge = get_verification_challenge(
                connection,
                account["id"],
                PURPOSE
            )

            if (
                challenge is None
                or challenge.consumed_at is not None
                or challenge.failed_attempts >= MAX_ATTEMPTS
            ):
                return False

            candidate = hash_otp(
                otp,
                challenge.id,
                PURPOSE,
                secret_key
            )

            if not hmac.compare_digest(
                candidate,
                challenge.otp_digest
            ):

                record_failed_attempt(
                    connection,
                    challenge.id
                )

                return False

            if not consume_verification_challenge(
                connection,
                challenge.id
            ):
                return False

            new_hash = hash_password(new_password)

            replace_password(
                connection,
                account["id"],
                new_hash
            )

        return True

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Password recovery failed: %s",
            type(error).__name__
        )

        raise PasswordResetUnavailableError(
            "Password recovery is currently unavailable."
        ) from None
