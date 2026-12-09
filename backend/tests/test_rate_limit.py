from unittest.mock import Mock, MagicMock

import pytest

from sqlalchemy.exc import SQLAlchemyError

from app.repositories.rate_limit_repository import (
    consume_rate_limit
)

from app.services import rate_limit_service as service


@pytest.mark.parametrize(
    "value,expected",
    [
        (1, True),
        (5, True),
        (None, False)
    ]
)
def test_rate_limit_repository(value, expected):

    connection = Mock()

    connection.execute.return_value \
        .scalar_one_or_none.return_value = value

    allowed = consume_rate_limit(
        connection,
        "login_account",
        "a" * 64,
        5,
        900
    )

    assert allowed is expected

    statement, parameters = (
        connection.execute.call_args.args
    )

    assert "ON CONFLICT" in str(statement)

    assert parameters["max_requests"] == 5

    assert parameters["window_seconds"] == 900


def test_subject_hash(monkeypatch):

    monkeypatch.setattr(
        service,
        "get_otp_secret_key",
        lambda: b"a" * 32
    )

    first = service.hash_rate_limit_subject(
        "login_account",
        "test@example.com"
    )

    second = service.hash_rate_limit_subject(
        "login_account",
        "test@example.com"
    )

    third = service.hash_rate_limit_subject(
        "otp_account",
        "test@example.com"
    )

    assert len(first) == 64

    assert first == second

    assert first != third


@pytest.fixture
def rate_context(monkeypatch):

    connection = Mock()

    engine = MagicMock()

    engine.begin.return_value \
        .__enter__.return_value = connection

    consume = Mock(return_value=True)

    monkeypatch.setattr(
        service,
        "get_app_engine",
        lambda: engine
    )

    monkeypatch.setattr(
        service,
        "get_otp_secret_key",
        lambda: b"a" * 32
    )

    monkeypatch.setattr(
        service,
        "consume_rate_limit",
        consume
    )

    return engine, consume


def test_allowed_request(rate_context):

    _, consume = rate_context

    service.enforce_rate_limit(
        "login_account",
        "test@example.com",
        10,
        900
    )

    consume.assert_called_once()


def test_rate_limit_exceeded(rate_context):

    engine, consume = rate_context

    consume.return_value = False

    with pytest.raises(
        service.RateLimitExceededError
    ):

        service.enforce_rate_limit(
            "login_account",
            "test@example.com",
            10,
            900
        )

    engine.begin.return_value \
        .__exit__.assert_called_once_with(
            None, None, None
        )


def test_rate_limit_database_failure(rate_context):

    _, consume = rate_context

    consume.side_effect = SQLAlchemyError(
        "Private database information"
    )

    with pytest.raises(
        service.RateLimitUnavailableError
    ) as error:

        service.enforce_rate_limit(
            "login_account",
            "test@example.com",
            10,
            900
        )

    assert "Private" not in str(error.value)


@pytest.mark.parametrize(
    "limit,window",
    [
        (0, 900),
        (10, 0),
        (-1, 900)
    ]
)
def test_invalid_rate_limit_policy(limit, window):

    with pytest.raises(ValueError):

        service.enforce_rate_limit(
            "login_account",
            "test@example.com",
            limit,
            window
        )
