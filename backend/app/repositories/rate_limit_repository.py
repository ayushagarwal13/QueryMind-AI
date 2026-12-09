from sqlalchemy import text
from sqlalchemy.engine import Connection


def consume_rate_limit(
    connection: Connection,
    scope: str,
    subject_hash: str,
    max_requests: int,
    window_seconds: int
) -> bool:

    if max_requests < 1 or window_seconds < 1:

        raise ValueError(
            "Invalid rate limit configuration."
        )

    statement = text("""
        INSERT INTO app_data.auth_rate_limits AS bucket (
            scope,
            subject_hash,
            request_count,
            window_started_at,
            expires_at
        )

        VALUES (
            :scope,
            :subject_hash,
            1,
            statement_timestamp(),
            statement_timestamp()
                + make_interval(secs => :window_seconds)
        )

        ON CONFLICT (scope, subject_hash)

        DO UPDATE SET

            request_count = CASE

                WHEN bucket.expires_at
                    <= statement_timestamp()

                THEN 1

                ELSE bucket.request_count + 1

            END,

            window_started_at = CASE

                WHEN bucket.expires_at
                    <= statement_timestamp()

                THEN statement_timestamp()

                ELSE bucket.window_started_at

            END,

            expires_at = CASE

                WHEN bucket.expires_at
                    <= statement_timestamp()

                THEN statement_timestamp()
                    + make_interval(
                        secs => :window_seconds
                    )

                ELSE bucket.expires_at

            END

        WHERE

            bucket.expires_at <= statement_timestamp()

            OR

            bucket.request_count < :max_requests

        RETURNING request_count
    """)

    result = connection.execute(
        statement,
        {
            "scope": scope,
            "subject_hash": subject_hash,
            "max_requests": max_requests,
            "window_seconds": window_seconds
        }
    ).scalar_one_or_none()

    return result is not None
