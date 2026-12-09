from unittest.mock import Mock

from uuid import uuid4

import pytest

from app.repositories.email_verification_repository import (
    get_locked_verification_account,
    mark_email_verified
)


def test_get_locked_account():

    connection = Mock()

    user_id = uuid4()

    connection.execute.return_value \
        .mappings.return_value \
        .one_or_none.return_value = {
            "id": user_id,
            "email": "test@example.com",
            "email_verified_at": None
        }

    account = get_locked_verification_account(
        connection,
        user_id
    )

    assert account.id == user_id

    assert account.email == "test@example.com"

    assert account.email_verified_at is None

    statement, parameters = (
        connection.execute.call_args.args
    )

    assert "FOR UPDATE" in str(statement)

    assert "is_active = TRUE" in str(statement)

    assert parameters["user_id"] == user_id


def test_missing_account():

    connection = Mock()

    connection.execute.return_value \
        .mappings.return_value \
        .one_or_none.return_value = None

    assert get_locked_verification_account(
        connection,
        uuid4()
    ) is None


@pytest.mark.parametrize("rowcount", [0, 1])
def test_mark_email_verified(rowcount):

    connection = Mock()

    user_id = uuid4()

    connection.execute.return_value.rowcount = rowcount

    result = mark_email_verified(
        connection,
        user_id
    )

    assert result is (rowcount == 1)

    statement, parameters = (
        connection.execute.call_args.args
    )

    assert "email_verified_at IS NULL" in str(statement)

    assert "is_active = TRUE" in str(statement)

    assert parameters["user_id"] == user_id
