from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection


@dataclass(frozen=True)
class VerificationAccount:

    id: UUID

    email: str

    email_verified_at: datetime | None


def get_locked_verification_account(
    connection: Connection,
    user_id: UUID
) -> VerificationAccount | None:

    statement = text("""
        SELECT
            id,
            email,
            email_verified_at
        FROM app_data.users
        WHERE id = :user_id
          AND is_active = TRUE
        FOR UPDATE
    """)

    row = connection.execute(
        statement,
        {"user_id": user_id}
    ).mappings().one_or_none()

    if row is None:

        return None

    return VerificationAccount(**dict(row))


def mark_email_verified(
    connection: Connection,
    user_id: UUID
) -> bool:

    statement = text("""
        UPDATE app_data.users

        SET
            email_verified_at = statement_timestamp(),
            updated_at = statement_timestamp()

        WHERE id = :user_id
          AND is_active = TRUE
          AND email_verified_at IS NULL
    """)

    result = connection.execute(
        statement,
        {"user_id": user_id}
    )

    return result.rowcount == 1
