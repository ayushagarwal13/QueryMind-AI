from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.repositories.session_repository import (
    create_session,
    get_session_user,
    revoke_session
)


# TEST 1 — SUCCESSFUL SESSION CREATION

def test_create_session():

    connection = MagicMock()

    user_id = uuid4()

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(days=7)
    )

    token_hash = "a" * 64

    connection.execute.return_value \
        .scalar_one_or_none.return_value = expires_at

    result = create_session(
        connection=connection,
        user_id=user_id,
        token_hash=token_hash,
        expected_password_hash="test-password-hash",
        ttl_seconds=604800
    )

    assert result == expires_at

    args = connection.execute.call_args.args

    statement = str(args[0])

    assert "INSERT INTO app_data.sessions" in statement

    assert "is_active = TRUE" in statement

    assert "password_hash = :expected_password_hash" in statement

    assert args[1] == {
        "user_id": user_id,
        "token_hash": token_hash,
        "expected_password_hash": "test-password-hash",
        "ttl_seconds": 604800
    }

    assert token_hash not in statement

    connection.commit.assert_not_called()


# TEST 2 — USER NO LONGER ELIGIBLE

def test_session_creation_rejected():

    connection = MagicMock()

    connection.execute.return_value \
        .scalar_one_or_none.return_value = None

    result = create_session(
        connection=connection,
        user_id=uuid4(),
        token_hash="a" * 64,
        expected_password_hash="test-password-hash",
        ttl_seconds=604800
    )

    assert result is None


# TEST 3 — AUTHENTICATED USER RETRIEVAL

def test_get_session_user():

    connection = MagicMock()

    row = {
        "id": uuid4(),
        "name": "Test User",
        "email": "user@example.com",
        "created_at": datetime.now(timezone.utc)
    }

    connection.execute.return_value \
        .mappings.return_value \
        .one_or_none.return_value = row

    result = get_session_user(
        connection,
        "a" * 64
    )

    assert result is not None

    assert result.id == row["id"]

    assert result.email == row["email"]

    statement = str(
        connection.execute.call_args.args[0]
    )

    assert "s.revoked_at IS NULL" in statement

    assert "s.expires_at > NOW()" in statement

    assert "u.is_active = TRUE" in statement

    assert "password_hash" not in result.model_dump()


# TEST 4 — INVALID OR EXPIRED SESSION

def test_session_not_found():

    connection = MagicMock()

    connection.execute.return_value \
        .mappings.return_value \
        .one_or_none.return_value = None

    assert get_session_user(
        connection,
        "a" * 64
    ) is None


# TESTS 5-6 — SESSION REVOCATION

@pytest.mark.parametrize(
    "rowcount,expected",
    [
        (1, True),
        (0, False)
    ]
)
def test_revoke_session(rowcount, expected):

    connection = MagicMock()

    connection.execute.return_value.rowcount = (
        rowcount
    )

    result = revoke_session(
        connection,
        "a" * 64
    )

    assert result is expected

    args = connection.execute.call_args.args

    statement = str(args[0])

    assert "UPDATE app_data.sessions" in statement

    assert "SET revoked_at = NOW()" in statement

    assert "revoked_at IS NULL" in statement

    assert args[1] == {
        "token_hash": "a" * 64
    }

    connection.commit.assert_not_called()
