from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection


def get_locked_reset_account(
    connection: Connection,
    email: str
):

    return connection.execute(
        text("""
            SELECT id, email
            FROM app_data.users
            WHERE email = :email
              AND is_active = TRUE
            FOR UPDATE
        """),
        {"email": email}
    ).mappings().one_or_none()


def replace_password(
    connection: Connection,
    user_id: UUID,
    password_hash: str
) -> None:

    result = connection.execute(
        text("""
            UPDATE app_data.users
            SET password_hash = :password_hash,
                email_verified_at = COALESCE(
                    email_verified_at,
                    statement_timestamp()
                ),
                updated_at = statement_timestamp()
            WHERE id = :user_id
              AND is_active = TRUE
        """),
        {
            "user_id": user_id,
            "password_hash": password_hash
        }
    )

    if result.rowcount != 1:

        raise RuntimeError(
            "Password update failed."
        )

    connection.execute(
        text("""
            UPDATE app_data.sessions
            SET revoked_at = statement_timestamp()
            WHERE user_id = :user_id
              AND revoked_at IS NULL
        """),
        {"user_id": user_id}
    )

    connection.execute(
        text("""
            UPDATE app_data.verification_challenges
            SET failed_attempts = 5
            WHERE user_id = :user_id
              AND purpose = 'email_verification'
              AND consumed_at IS NULL
        """),
        {"user_id": user_id}
    )
