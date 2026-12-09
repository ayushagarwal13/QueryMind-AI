from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.security.otp_security import (
    OTP_TTL_SECONDS,
    OTP_MAX_ATTEMPTS,
    OTP_RESEND_COOLDOWN_SECONDS
)


# VERIFICATION CHALLENGE MODEL

@dataclass(frozen=True)
class VerificationChallenge:

    id: UUID
    user_id: UUID
    purpose: str

    otp_digest: str = field(repr=False)

    failed_attempts: int
    created_at: datetime
    expires_at: datetime
    consumed_at: datetime | None


# LOCK ACTIVE USER FOR VERIFICATION OPERATIONS

def lock_verification_user(
    connection: Connection,
    user_id: UUID
) -> bool:

    statement = text("""
        SELECT id
        FROM app_data.users
        WHERE id = :user_id
          AND is_active = TRUE
        FOR UPDATE
    """)

    result = connection.execute(
        statement,
        {"user_id": user_id}
    ).scalar_one_or_none()

    return result is not None


# CREATE OR REPLACE VERIFICATION CHALLENGE

def create_verification_challenge(
    connection: Connection,
    challenge_id: UUID,
    user_id: UUID,
    purpose: str,
    otp_digest: str
) -> UUID | None:

    statement = text("""
        INSERT INTO app_data.verification_challenges (
            id,
            user_id,
            purpose,
            otp_digest,
            failed_attempts,
            created_at,
            expires_at,
            consumed_at
        )
        VALUES (
            :challenge_id,
            :user_id,
            :purpose,
            :otp_digest,
            0,
            statement_timestamp(),
            statement_timestamp()
                + make_interval(secs => :ttl_seconds),
            NULL
        )

        ON CONFLICT (user_id, purpose)

        DO UPDATE SET
            id = EXCLUDED.id,
            otp_digest = EXCLUDED.otp_digest,
            failed_attempts = 0,
            created_at = EXCLUDED.created_at,
            expires_at = EXCLUDED.expires_at,
            consumed_at = NULL

        WHERE verification_challenges.created_at
            <= EXCLUDED.created_at
                - make_interval(secs => :cooldown_seconds)

        RETURNING id
    """)

    return connection.execute(
        statement,
        {
            "challenge_id": challenge_id,
            "user_id": user_id,
            "purpose": purpose,
            "otp_digest": otp_digest,
            "ttl_seconds": OTP_TTL_SECONDS,
            "cooldown_seconds": OTP_RESEND_COOLDOWN_SECONDS
        }
    ).scalar_one_or_none()


# RETRIEVE AND LOCK CURRENT CHALLENGE

def get_verification_challenge(
    connection: Connection,
    user_id: UUID,
    purpose: str
) -> VerificationChallenge | None:

    statement = text("""
        SELECT
            id,
            user_id,
            purpose,
            otp_digest,
            failed_attempts,
            created_at,
            expires_at,
            consumed_at
        FROM app_data.verification_challenges
        WHERE user_id = :user_id
          AND purpose = :purpose
        FOR UPDATE
    """)

    row = connection.execute(
        statement,
        {
            "user_id": user_id,
            "purpose": purpose
        }
    ).mappings().one_or_none()

    if row is None:

        return None

    return VerificationChallenge(**dict(row))


# RECORD INCORRECT OTP ATTEMPT

def record_failed_attempt(
    connection: Connection,
    challenge_id: UUID
) -> bool:

    statement = text("""
        UPDATE app_data.verification_challenges

        SET failed_attempts = failed_attempts + 1

        WHERE id = :challenge_id
          AND consumed_at IS NULL
          AND expires_at > statement_timestamp()
          AND failed_attempts < :max_attempts
    """)

    result = connection.execute(
        statement,
        {
            "challenge_id": challenge_id,
            "max_attempts": OTP_MAX_ATTEMPTS
        }
    )

    return result.rowcount == 1


# MARK OTP AS SUCCESSFULLY CONSUMED

def consume_verification_challenge(
    connection: Connection,
    challenge_id: UUID
) -> bool:

    statement = text("""
        UPDATE app_data.verification_challenges

        SET consumed_at = statement_timestamp()

        WHERE id = :challenge_id
          AND consumed_at IS NULL
          AND expires_at > statement_timestamp()
          AND failed_attempts < :max_attempts
    """)

    result = connection.execute(
        statement,
        {
            "challenge_id": challenge_id,
            "max_attempts": OTP_MAX_ATTEMPTS
        }
    )

    return result.rowcount == 1
