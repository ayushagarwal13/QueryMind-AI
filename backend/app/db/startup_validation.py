from sqlalchemy import text

from app.db.readonly_connection import (
    get_reader_engine,
    READER_USERNAME
)


class DatabaseStartupError(RuntimeError):

    pass


def validate_reader_connection() -> None:

    try:

        engine = get_reader_engine()

        with engine.connect() as connection:

            # Verify the authenticated database user
            # and its existing read-only configuration.

            result = connection.execute(

                text("""
                    SELECT
                        current_user,
                        current_setting(
                            'transaction_read_only'
                        ),
                        current_setting(
                            'default_transaction_read_only'
                        )
                """)

            ).one()

            username, readonly, default_readonly = result

            # Verify the correct database role.

            if username != READER_USERNAME:

                raise DatabaseStartupError(
                    "Unexpected reader database user."
                )

            # Verify read-only configuration.

            if readonly != "on" or default_readonly != "on":

                raise DatabaseStartupError(
                    "Reader database connection is not read-only."
                )

            # Verify access to an analytical table.

            connection.execute(
                text("""
                    SELECT 1
                    FROM public.customers
                    LIMIT 1
                """)
            )

    except DatabaseStartupError:

        raise

    except Exception:

        raise DatabaseStartupError(
            "Reader database connection validation failed."
        ) from None
