import os

import pytest

from sqlalchemy import text

from app.db.app_connection import get_app_engine


pytestmark = pytest.mark.skipif(
    os.getenv("QUERYMIND_RUN_DB_TESTS") != "1",
    reason="Database integration opt-in required."
)


@pytest.mark.parametrize(
    "role,database,expected",
    [
        ("querymind_reader", "querymind_db", True),
        ("querymind_reader", "querymind_app_db", False),
        ("querymind_app_user", "querymind_db", False),
        ("querymind_app_user", "querymind_app_db", True)
    ]
)
def test_database_connection_permissions(
    role,
    database,
    expected
):

    with get_app_engine().connect() as connection:

        result = connection.execute(
            text("""
                SELECT has_database_privilege(
                    :role,
                    :database,
                    'CONNECT'
                )
            """),
            {
                "role": role,
                "database": database
            }
        ).scalar_one()

        assert result is expected


@pytest.mark.parametrize(
    "privilege",
    ["CREATE", "TEMPORARY"]
)
def test_reader_database_permissions(privilege):

    with get_app_engine().connect() as connection:

        result = connection.execute(
            text("""
                SELECT has_database_privilege(
                    'querymind_reader',
                    'querymind_db',
                    :privilege
                )
            """),
            {"privilege": privilege}
        ).scalar_one()

        assert result is False


@pytest.mark.parametrize(
    "role",
    ["querymind_reader", "querymind_app_user"]
)
def test_no_elevated_database_privileges(role):

    with get_app_engine().connect() as connection:

        row = connection.execute(
            text("""
                SELECT
                    rolsuper,
                    rolcreatedb,
                    rolcreaterole,
                    rolreplication,
                    rolbypassrls
                FROM pg_roles
                WHERE rolname = :role
            """),
            {"role": role}
        ).mappings().one()

        assert not any(row.values())
