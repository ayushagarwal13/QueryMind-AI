import json

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection


HISTORY_LIMIT = 50
SAVED_LIMIT = 20
MAX_PAYLOAD_BYTES = 480 * 1024


class HistoryQuotaError(RuntimeError):
    pass


def lock_history_owner(
    connection: Connection,
    user_id: UUID
) -> None:

    owner = connection.execute(
        text("""
            SELECT id
            FROM app_data.users
            WHERE id = :user_id
              AND is_active = TRUE
              AND email_verified_at IS NOT NULL
            FOR UPDATE
        """),
        {"user_id": user_id}
    ).scalar_one_or_none()

    if owner is None:
        raise RuntimeError("Account unavailable.")


def prune_history(
    connection: Connection,
    user_id: UUID
) -> None:

    connection.execute(
        text("""
            DELETE FROM app_data.query_history
            WHERE user_id = :user_id
              AND is_saved = FALSE
              AND id IN (
                  SELECT id
                  FROM app_data.query_history
                  WHERE user_id = :user_id
                    AND is_saved = FALSE
                  ORDER BY created_at DESC, id DESC
                  OFFSET :history_limit
              )
        """),
        {
            "user_id": user_id,
            "history_limit": HISTORY_LIMIT
        }
    )


def format_entry(row) -> dict:

    return {
        **row["payload"],
        "id": str(row["id"]),
        "timestamp": row["created_at"].isoformat(),
        "saved": row["is_saved"]
    }


def insert_history(
    connection: Connection,
    user_id: UUID,
    payload: dict
) -> dict:

    clean_payload = {
        key: value
        for key, value in payload.items()
        if key not in {
            "id",
            "timestamp",
            "saved",
            "history_warning"
        }
    }

    serialized = json.dumps(
        clean_payload,
        ensure_ascii=False,
        allow_nan=False
    )

    if len(serialized.encode("utf-8")) > MAX_PAYLOAD_BYTES:

        raise HistoryQuotaError(
            "Result exceeds the history storage limit."
        )

    lock_history_owner(connection, user_id)

    row = connection.execute(
        text("""
            INSERT INTO app_data.query_history (
                user_id,
                payload
            )
            VALUES (
                :user_id,
                CAST(:payload AS JSONB)
            )
            RETURNING
                id,
                payload,
                is_saved,
                created_at
        """),
        {
            "user_id": user_id,
            "payload": serialized
        }
    ).mappings().one()

    entry = format_entry(row)

    prune_history(connection, user_id)

    return entry


def list_history(
    connection: Connection,
    user_id: UUID
) -> list[dict]:

    rows = connection.execute(
        text("""
            SELECT
                id,
                is_saved,
                created_at,

                (payload - 'result')
                || jsonb_build_object(
                    'result',
                    CASE
                        WHEN jsonb_typeof(payload->'result')
                            = 'object'
                        THEN jsonb_build_object(
                            'row_count',
                            payload->'result'->'row_count'
                        )
                        ELSE 'null'::jsonb
                    END
                ) AS payload

            FROM app_data.query_history

            WHERE user_id = :user_id

            ORDER BY created_at DESC, id DESC

            LIMIT :entry_limit
        """),
        {
            "user_id": user_id,
            "entry_limit": HISTORY_LIMIT + SAVED_LIMIT
        }
    ).mappings().all()

    return [format_entry(row) for row in rows]


def get_history_entry(
    connection: Connection,
    user_id: UUID,
    entry_id: UUID
) -> dict | None:

    row = connection.execute(
        text("""
            SELECT
                id,
                payload,
                is_saved,
                created_at
            FROM app_data.query_history
            WHERE user_id = :user_id
              AND id = :entry_id
        """),
        {
            "user_id": user_id,
            "entry_id": entry_id
        }
    ).mappings().one_or_none()

    return format_entry(row) if row else None


def update_saved_status(
    connection: Connection,
    user_id: UUID,
    entry_id: UUID,
    saved: bool
) -> dict | None:

    lock_history_owner(connection, user_id)

    entry = get_history_entry(
        connection,
        user_id,
        entry_id
    )

    if entry is None:
        return None

    if saved and not entry["saved"]:

        count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM app_data.query_history
                WHERE user_id = :user_id
                  AND is_saved = TRUE
            """),
            {"user_id": user_id}
        ).scalar_one()

        if count >= SAVED_LIMIT:

            raise HistoryQuotaError(
                "Maximum 20 saved results allowed."
            )

    connection.execute(
        text("""
            UPDATE app_data.query_history
            SET is_saved = :saved
            WHERE user_id = :user_id
              AND id = :entry_id
        """),
        {
            "saved": saved,
            "user_id": user_id,
            "entry_id": entry_id
        }
    )

    prune_history(connection, user_id)

    retained = get_history_entry(
        connection,
        user_id,
        entry_id
    ) is not None

    return {
        "saved": saved,
        "retained": retained
    }


def delete_history_entry(
    connection: Connection,
    user_id: UUID,
    entry_id: UUID
) -> bool:

    lock_history_owner(connection, user_id)

    result = connection.execute(
        text("""
            DELETE FROM app_data.query_history
            WHERE user_id = :user_id
              AND id = :entry_id
        """),
        {
            "user_id": user_id,
            "entry_id": entry_id
        }
    )

    return result.rowcount == 1
