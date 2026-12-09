from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

from app.repositories.user_repository import (
    create_user,
    get_user_by_email
)


def make_user_row():

    return {

        "id": uuid4(),

        "name": "Test User",

        "email": "user@example.com",

        "created_at": datetime.now(timezone.utc)

    }


def mock_connection(row):

    connection = MagicMock()

    connection.execute.return_value \
        .mappings.return_value \
        .one_or_none.return_value = row

    return connection


# TEST 1 — SUCCESSFUL USER CREATION

def test_create_user():

    row = make_user_row()

    connection = mock_connection(row)

    profile = create_user(

        connection=connection,

        name="Test User",

        email="user@example.com",

        password_hash="test-encoded-hash"

    )

    assert profile is not None

    assert profile.id == row["id"]

    assert profile.name == "Test User"

    assert profile.email == "user@example.com"

    args = connection.execute.call_args.args

    statement = str(args[0])

    parameters = args[1]

    assert "INSERT INTO app_data.users" in statement

    assert "ON CONFLICT (email) DO NOTHING" in statement

    assert parameters == {

        "name": "Test User",

        "email": "user@example.com",

        "password_hash": "test-encoded-hash"

    }

    assert "test-encoded-hash" not in statement

    assert "password_hash" not in profile.model_dump()

    connection.commit.assert_not_called()


# TEST 2 — DUPLICATE USER REGISTRATION

def test_duplicate_user():

    connection = mock_connection(None)

    result = create_user(

        connection=connection,

        name="Test User",

        email="user@example.com",

        password_hash="test-encoded-hash"

    )

    assert result is None

    connection.execute.assert_called_once()

    connection.commit.assert_not_called()


# TEST 3 — FIND EXISTING USER

def test_find_existing_user():

    row = make_user_row()

    row["password_hash"] = "test-private-hash"

    row["is_active"] = True

    connection = mock_connection(row)

    result = get_user_by_email(

        connection,

        "user@example.com"

    )

    assert result is not None

    assert result.profile.id == row["id"]

    assert result.profile.email == "user@example.com"

    assert result.is_active is True

    assert result.password_hash == "test-private-hash"

    assert "test-private-hash" not in repr(result)

    args = connection.execute.call_args.args

    assert "WHERE email = :email" in str(args[0])

    assert args[1] == {

        "email": "user@example.com"

    }


# TEST 4 — USER DOES NOT EXIST

def test_user_not_found():

    connection = mock_connection(None)

    result = get_user_by_email(

        connection,

        "missing@example.com"

    )

    assert result is None

    connection.execute.assert_called_once()
