import logging

from dataclasses import dataclass, field

from uuid import UUID, uuid4

from sqlalchemy.exc import SQLAlchemyError

from app.db.app_connection import get_app_engine

from app.repositories.email_verification_repository import (
    get_locked_verification_account,
    mark_email_verified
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
    hash_otp,
    verify_otp,
    OTP_MAX_ATTEMPTS
)

from app.security.otp_key import get_otp_secret_key


logger = logging.getLogger(__name__)

PURPOSE = "email_verification"


# CUSTOM EXCEPTIONS

class VerificationNotEligibleError(RuntimeError):
    pass


class VerificationCooldownError(RuntimeError):
    pass


class VerificationUnavailableError(RuntimeError):
    pass


# INTERNAL OTP DELIVERY MODEL

@dataclass(frozen=True)
class IssuedEmailVerification:

    challenge_id: UUID

    email: str = field(repr=False)

    otp: str = field(repr=False)


# ISSUE EMAIL VERIFICATION OTP

def issue_email_verification(
    user_id: UUID
) -> IssuedEmailVerification:

    try:

        secret_key = get_otp_secret_key()

        challenge_id = uuid4()

        otp = generate_otp()

        digest = hash_otp(
            otp=otp,
            challenge_id=challenge_id,
            purpose=PURPOSE,
            secret_key=secret_key
        )

        engine = get_app_engine()

        with engine.begin() as connection:

            account = get_locked_verification_account(
                connection,
                user_id
            )

            if (
                account is None
                or account.email_verified_at is not None
            ):

                raise VerificationNotEligibleError(
                    "Account is not eligible for verification."
                )

            created_id = create_verification_challenge(
                connection=connection,
                challenge_id=challenge_id,
                user_id=user_id,
                purpose=PURPOSE,
                otp_digest=digest
            )

            if created_id is None:

                raise VerificationCooldownError(
                    "Please wait before requesting another code."
                )

            result = IssuedEmailVerification(
                challenge_id=created_id,
                email=account.email,
                otp=otp
            )

        return result

    except (
        VerificationNotEligibleError,
        VerificationCooldownError
    ):

        raise

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Unable to issue email verification: %s",
            type(error).__name__
        )

        raise VerificationUnavailableError(
            "Email verification is currently unavailable."
        ) from None


# VERIFY EMAIL OTP

def verify_email(
    user_id: UUID,
    challenge_id: UUID,
    otp: str
) -> bool:

    if not validate_otp(otp):

        return False

    if not isinstance(challenge_id, UUID):

        return False

    try:

        secret_key = get_otp_secret_key()

        engine = get_app_engine()

        with engine.begin() as connection:

            account = get_locked_verification_account(
                connection,
                user_id
            )

            if (
                account is None
                or account.email_verified_at is not None
            ):

                return False

            challenge = get_verification_challenge(
                connection,
                user_id,
                PURPOSE
            )

            if challenge is None:

                return False

            if challenge.id != challenge_id:

                return False

            if challenge.consumed_at is not None:

                return False

            if challenge.failed_attempts >= OTP_MAX_ATTEMPTS:

                return False

            valid_otp = verify_otp(
                otp=otp,
                stored_digest=challenge.otp_digest,
                challenge_id=challenge.id,
                purpose=PURPOSE,
                secret_key=secret_key
            )

            if not valid_otp:

                record_failed_attempt(
                    connection,
                    challenge.id
                )

                return False

            consumed = consume_verification_challenge(
                connection,
                challenge.id
            )

            if not consumed:

                return False

            verified = mark_email_verified(
                connection,
                user_id
            )

            if not verified:

                raise RuntimeError(
                    "Unable to update verification state."
                )

        return True

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Unable to verify email: %s",
            type(error).__name__
        )

        raise VerificationUnavailableError(
            "Email verification is currently unavailable."
        ) from None
