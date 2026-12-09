from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.schemas.auth import UserProfile


@dataclass(frozen=True)
class UserRecord:

    profile: UserProfile
    is_active: bool
    password_hash: str = field(repr=False)
    email_verified_at: datetime | None = None


def create_user(
    connection: Connection,
    name: str,
    email: str,
    password_hash: str
) -> UserProfile | None:

    statement = text("""
        INSERT INTO app_data.users (
            full_name,
            email,
            password_hash
        )
        VALUES (
            :name,
            :email,
            :password_hash
        )
        ON CONFLICT (email) DO NOTHING

        RETURNING
            id,
            full_name AS name,
            email,
            created_at
    """)

    row = connection.execute(
        statement,
        {
            "name": name,
            "email": email,
            "password_hash": password_hash
        }
    ).mappings().one_or_none()

    if row is None:

        return None

    return UserProfile.model_validate(dict(row))


def get_user_by_email(
    connection: Connection,
    email: str
) -> UserRecord | None:

    statement = text("""
        SELECT
            id,
            full_name AS name,
            email,
            password_hash,
            is_active,
            created_at,
            email_verified_at
        FROM app_data.users
        WHERE email = :email
    """)

    row = connection.execute(
        statement,
        {"email": email}
    ).mappings().one_or_none()

    if row is None:

        return None

    return UserRecord(
        profile=UserProfile.model_validate(dict(row)),
        is_active=row["is_active"],
        password_hash=row["password_hash"],
        email_verified_at=row.get("email_verified_at")
    )
