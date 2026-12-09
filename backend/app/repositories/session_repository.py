from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.schemas.auth import UserProfile


def create_session(
    connection: Connection,
    user_id: UUID,
    token_hash: str,
    expected_password_hash: str,
    ttl_seconds: int
) -> datetime | None:

    statement = text("""
        WITH eligible_user AS (

            SELECT id
            FROM app_data.users
            WHERE id = :user_id
              AND is_active = TRUE
              AND email_verified_at IS NOT NULL
              AND password_hash = :expected_password_hash
            FOR UPDATE

        )

        INSERT INTO app_data.sessions (
            user_id,
            token_hash,
            expires_at
        )

        SELECT
            id,
            :token_hash,
            NOW() + make_interval(secs => :ttl_seconds)

        FROM eligible_user

        RETURNING expires_at
    """)

    return connection.execute(
        statement,
        {
            "user_id": user_id,
            "token_hash": token_hash,
            "expected_password_hash": expected_password_hash,
            "ttl_seconds": ttl_seconds
        }
    ).scalar_one_or_none()


def get_session_user(
    connection: Connection,
    token_hash: str
) -> UserProfile | None:

    statement = text("""
        SELECT
            u.id,
            u.full_name AS name,
            u.email,
            u.created_at

        FROM app_data.sessions s

        JOIN app_data.users u
            ON s.user_id = u.id

        WHERE s.token_hash = :token_hash
          AND s.revoked_at IS NULL
          AND s.expires_at > NOW()
          AND u.is_active = TRUE
          AND u.email_verified_at IS NOT NULL
    """)

    row = connection.execute(
        statement,
        {"token_hash": token_hash}
    ).mappings().one_or_none()

    if row is None:

        return None

    return UserProfile.model_validate(dict(row))


def revoke_session(
    connection: Connection,
    token_hash: str
) -> bool:

    result = connection.execute(
        text("""
            UPDATE app_data.sessions
            SET revoked_at = NOW()
            WHERE token_hash = :token_hash
              AND revoked_at IS NULL
        """),
        {"token_hash": token_hash}
    )

    return result.rowcount == 1
