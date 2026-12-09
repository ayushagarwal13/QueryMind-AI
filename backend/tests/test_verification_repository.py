from datetime import datetime, timedelta, timezone

from unittest.mock import Mock

from uuid import uuid4

import pytest

from app.repositories.verification_repository import (
    VerificationChallenge,
    lock_verification_user,
    create_verification_challenge,
    get_verification_challenge,
    record_failed_attempt,
    consume_verification_challenge
)


PURPOSE = "email_verification"

TEST_DIGEST = "a" * 64


@pytest.fixture
def connection():

    return Mock()


# USER LOCK TESTS

@pytest.mark.parametrize("exists", [True, False])
def test_lock_verification_user(connection, exists):

    user_id = uuid4()

    connection.execute.return_value \
        .scalar_one_or_none.return_value = (
            user_id if exists else None
        )

    result = lock_verification_user(
        connection,
        user_id
    )

    assert result is exists

    statement, parameters = (
        connection.execute.call_args.args
    )

    assert "FOR UPDATE" in str(statement)

    assert parameters["user_id"] == user_id


# CHALLENGE CREATION TESTS

@pytest.mark.parametrize("created", [True, False])
def test_create_challenge(connection, created):

    challenge_id = uuid4()

    user_id = uuid4()

    expected = challenge_id if created else None

    connection.execute.return_value \
        .scalar_one_or_none.return_value = expected

    result = create_verification_challenge(
        connection,
        challenge_id,
        user_id,
        PURPOSE,
        TEST_DIGEST
    )

    assert result == expected

    statement, parameters = (
        connection.execute.call_args.args
    )

    assert "ON CONFLICT" in str(statement)

    assert parameters["challenge_id"] == challenge_id

    assert parameters["user_id"] == user_id

    assert parameters["otp_digest"] == TEST_DIGEST

    assert parameters["ttl_seconds"] == 600

    assert parameters["cooldown_seconds"] == 60


# CHALLENGE RETRIEVAL

def test_get_challenge(connection):

    now = datetime.now(timezone.utc)

    user_id = uuid4()

    challenge_id = uuid4()

    row = {
        "id": challenge_id,
        "user_id": user_id,
        "purpose": PURPOSE,
        "otp_digest": TEST_DIGEST,
        "failed_attempts": 0,
        "created_at": now,
        "expires_at": now + timedelta(minutes=10),
        "consumed_at": None
    }

    connection.execute.return_value \
        .mappings.return_value \
        .one_or_none.return_value = row

    result = get_verification_challenge(
        connection,
        user_id,
        PURPOSE
    )

    assert isinstance(result, VerificationChallenge)

    assert result.id == challenge_id

    assert result.user_id == user_id

    assert result.failed_attempts == 0

    assert result.consumed_at is None

    assert TEST_DIGEST not in repr(result)

    statement, _ = connection.execute.call_args.args

    assert "FOR UPDATE" in str(statement)


def test_missing_challenge(connection):

    connection.execute.return_value \
        .mappings.return_value \
        .one_or_none.return_value = None

    result = get_verification_challenge(
        connection,
        uuid4(),
        PURPOSE
    )

    assert result is None


# FAILED ATTEMPT TRACKING

@pytest.mark.parametrize("rowcount", [0, 1])
def test_record_failed_attempt(connection, rowcount):

    challenge_id = uuid4()

    connection.execute.return_value.rowcount = rowcount

    result = record_failed_attempt(
        connection,
        challenge_id
    )

    assert result is (rowcount == 1)

    statement, parameters = (
        connection.execute.call_args.args
    )

    assert "failed_attempts + 1" in str(statement)

    assert "consumed_at IS NULL" in str(statement)

    assert "expires_at > statement_timestamp()" in str(
        statement
    )

    assert parameters["max_attempts"] == 5


# CHALLENGE CONSUMPTION

@pytest.mark.parametrize("rowcount", [0, 1])
def test_consume_challenge(connection, rowcount):

    challenge_id = uuid4()

    connection.execute.return_value.rowcount = rowcount

    result = consume_verification_challenge(
        connection,
        challenge_id
    )

    assert result is (rowcount == 1)

    statement, parameters = (
        connection.execute.call_args.args
    )

    assert "consumed_at IS NULL" in str(statement)

    assert "expires_at > statement_timestamp()" in str(
        statement
    )

    assert parameters["challenge_id"] == challenge_id

    assert parameters["max_attempts"] == 5
