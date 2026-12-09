from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.db.readonly_connection import (
    get_reader_engine
)


def verify_write_protection():

    engine = get_reader_engine()

    with engine.connect() as connection:

        try:

            connection.execute(
                text("SET TRANSACTION READ WRITE")
            )

            username = connection.execute(
                text("SELECT current_user")
            ).scalar_one()

            assert username == "querymind_reader"

            connection.execute(
                text("""
                    UPDATE public.customers
                    SET city = city
                    WHERE FALSE
                """)
            )

        except DBAPIError as error:

            assert error.orig.sqlstate == "42501"

            print("Unauthorized UPDATE: BLOCKED")

        else:

            raise AssertionError(
                "Reader account has unexpected write permissions."
            )

        finally:

            connection.rollback()


def verify_schema_permissions():

    engine = get_reader_engine()

    with engine.connect() as connection:

        can_create = connection.execute(
            text("""
                SELECT has_schema_privilege(
                    current_user,
                    'public',
                    'CREATE'
                )
            """)
        ).scalar_one()

        assert can_create is False

        print("Public schema CREATE permission: DENIED")


def verify_transaction_mode():

    engine = get_reader_engine()

    with engine.connect() as connection:

        connection.execute(
            text("SET TRANSACTION READ ONLY")
        )

        mode = connection.execute(
            text("SHOW transaction_read_only")
        ).scalar_one()

        assert mode == "on"

        print("Read-only transaction: ENABLED")


def verify_statement_timeout():

    engine = get_reader_engine()

    with engine.connect() as connection:

        try:

            connection.execute(
                text("SET TRANSACTION READ ONLY")
            )

            connection.execute(
                text(
                    "SET LOCAL statement_timeout = '100ms'"
                )
            )

            connection.execute(
                text("SELECT pg_catalog.pg_sleep(1)")
            )

        except DBAPIError as error:

            assert error.orig.sqlstate == "57014"

            print("Statement timeout: ENFORCED")

        else:

            raise AssertionError(
                "Statement timeout was not enforced."
            )

        finally:

            connection.rollback()


def main():

    verify_write_protection()

    verify_schema_permissions()

    verify_transaction_mode()

    verify_statement_timeout()

    print(
        "\nALL LIVE DATABASE SECURITY CHECKS PASSED"
    )


if __name__ == "__main__":

    main()
