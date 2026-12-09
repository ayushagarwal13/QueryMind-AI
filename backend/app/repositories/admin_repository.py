from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection


class AdminAccessDeniedError(RuntimeError):
    pass


def require_admin(
    connection: Connection,
    user_id: UUID
) -> None:

    result = connection.execute(
        text("""
            SELECT id
            FROM app_data.users
            WHERE id = :user_id
              AND role = 'admin'
              AND is_active = TRUE
              AND email_verified_at IS NOT NULL
            FOR SHARE
        """),
        {"user_id": user_id}
    ).scalar_one_or_none()

    if result is None:
        raise AdminAccessDeniedError(
            "Administrator access required."
        )


def get_platform_summary(
    connection: Connection
) -> dict:

    row = connection.execute(
        text("""
            SELECT

                (SELECT COUNT(*)
                 FROM app_data.users)
                    AS registered_users,

                (SELECT COUNT(*)
                 FROM app_data.users
                 WHERE email_verified_at IS NOT NULL)
                    AS verified_users,

                (SELECT COUNT(*)
                 FROM app_data.users
                 WHERE is_active = TRUE)
                    AS active_accounts,

                (SELECT COUNT(*)
                 FROM app_data.users
                 WHERE is_active = FALSE)
                    AS suspended_accounts,

                (SELECT COUNT(*)
                 FROM app_data.sessions s
                 JOIN app_data.users u
                   ON u.id = s.user_id
                 WHERE s.revoked_at IS NULL
                   AND s.expires_at > NOW()
                   AND u.is_active = TRUE
                   AND u.email_verified_at IS NOT NULL)
                    AS valid_sessions,

                (SELECT COUNT(*)
                 FROM app_data.query_history)
                    AS retained_queries,

                (SELECT COUNT(*)
                 FROM app_data.query_history
                 WHERE is_saved = TRUE)
                    AS saved_results,

                (SELECT COUNT(*)
                 FROM app_data.audit_events
                 WHERE created_at >=
                       NOW() - INTERVAL '24 hours')
                    AS recent_security_events
        """)
    ).mappings().one()

    return dict(row)


def list_users(
    connection: Connection,
    limit: int,
    offset: int
) -> dict:

    rows = connection.execute(
        text("""
            SELECT
                u.id,
                u.full_name AS name,
                u.email,
                u.role,
                u.is_active,
                u.created_at,
                u.email_verified_at,

                (
                    SELECT MAX(s.created_at)
                    FROM app_data.sessions s
                    WHERE s.user_id = u.id
                ) AS last_login_at,

                (
                    SELECT COUNT(*)
                    FROM app_data.sessions s
                    WHERE s.user_id = u.id
                      AND s.revoked_at IS NULL
                      AND s.expires_at > NOW()
                      AND u.is_active = TRUE
                      AND u.email_verified_at IS NOT NULL
                ) AS valid_sessions,

                (
                    SELECT COUNT(*)
                    FROM app_data.query_history h
                    WHERE h.user_id = u.id
                ) AS retained_queries

            FROM app_data.users u

            ORDER BY u.created_at DESC, u.id DESC

            LIMIT :limit
            OFFSET :offset
        """),
        {
            "limit": limit,
            "offset": offset
        }
    ).mappings().all()

    return {
        "users": [
            dict(row)
            for row in rows[:limit - 1]
        ],
        "has_more": len(rows) == limit
    }


def list_audit_events(
    connection: Connection,
    limit: int
) -> list[dict]:

    rows = connection.execute(
        text("""
            SELECT
                a.id,
                a.event_type,
                a.created_at,
                a.actor_user_id,
                a.target_user_id,
                actor.full_name AS actor_name,
                target.full_name AS target_name

            FROM app_data.audit_events a

            LEFT JOIN app_data.users actor
                ON actor.id = a.actor_user_id

            LEFT JOIN app_data.users target
                ON target.id = a.target_user_id

            ORDER BY a.created_at DESC, a.id DESC

            LIMIT :limit
        """),
        {"limit": limit}
    ).mappings().all()

    return [dict(row) for row in rows]


def lock_managed_account(
    connection: Connection,
    target_id: UUID
):

    return connection.execute(
        text("""
            SELECT id, is_active
            FROM app_data.users
            WHERE id = :target_id
              AND role = 'user'
            FOR UPDATE
        """),
        {"target_id": target_id}
    ).mappings().one_or_none()


def write_admin_audit(
    connection: Connection,
    actor_id: UUID,
    target_id: UUID,
    event_type: str
) -> None:

    connection.execute(
        text("""
            INSERT INTO app_data.audit_events (
                actor_user_id,
                target_user_id,
                event_type
            )
            VALUES (
                :actor_id,
                :target_id,
                :event_type
            )
        """),
        {
            "actor_id": actor_id,
            "target_id": target_id,
            "event_type": event_type
        }
    )


def revoke_user_sessions(
    connection: Connection,
    target_id: UUID
) -> int:

    result = connection.execute(
        text("""
            UPDATE app_data.sessions

            SET revoked_at = statement_timestamp()

            WHERE user_id = :target_id
              AND revoked_at IS NULL
        """),
        {"target_id": target_id}
    )

    return result.rowcount


def set_account_active(
    connection: Connection,
    actor_id: UUID,
    target_id: UUID,
    active: bool
) -> dict | None:

    account = lock_managed_account(
        connection,
        target_id
    )

    if account is None:
        return None

    if account["is_active"] == active:

        return {
            "is_active": active,
            "revoked_sessions": 0
        }

    connection.execute(
        text("""
            UPDATE app_data.users

            SET is_active = :active,
                updated_at = statement_timestamp()

            WHERE id = :target_id
              AND role = 'user'
        """),
        {
            "active": active,
            "target_id": target_id
        }
    )

    revoked = (
        revoke_user_sessions(
            connection,
            target_id
        )
        if not active
        else 0
    )

    write_admin_audit(
        connection,
        actor_id,
        target_id,
        (
            "admin_account_reactivated"
            if active
            else "admin_account_suspended"
        )
    )

    return {
        "is_active": active,
        "revoked_sessions": revoked
    }


def force_logout(
    connection: Connection,
    actor_id: UUID,
    target_id: UUID
) -> dict | None:

    if lock_managed_account(
        connection,
        target_id
    ) is None:

        return None

    revoked = revoke_user_sessions(
        connection,
        target_id
    )

    write_admin_audit(
        connection,
        actor_id,
        target_id,
        "admin_sessions_revoked"
    )

    return {
        "revoked_sessions": revoked
    }
