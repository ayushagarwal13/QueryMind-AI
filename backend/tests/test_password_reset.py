from types import SimpleNamespace
from unittest.mock import Mock, MagicMock
from uuid import uuid4

import pytest

from sqlalchemy.exc import SQLAlchemyError

from app.services import password_reset_service as service

from app.repositories.password_reset_repository import (
    replace_password
)

from app.security.otp_security import hash_otp


EMAIL = "test@example.com"

OTP = "123456"

PASSWORD = "QueryMind-New-Test-Password"

KEY = b"a" * 32


@pytest.fixture
def context(monkeypatch):

    user_id = uuid4()

    challenge_id = uuid4()

    engine = MagicMock()

    connection = Mock()

    engine.begin.return_value.__enter__.return_value = (
        connection
    )

    account = {
        "id": user_id,
        "email": EMAIL
    }

    challenge = SimpleNamespace(
        id=challenge_id,
        otp_digest=hash_otp(
            OTP,
            challenge_id,
            "password_reset",
            KEY
        ),
        consumed_at=None,
        failed_attempts=0
    )

    mocks = {
        "get_app_engine": Mock(return_value=engine),
        "get_otp_secret_key": Mock(return_value=KEY),
        "generate_otp": Mock(return_value=OTP),
        "uuid4": Mock(return_value=challenge_id),
        "get_locked_reset_account": Mock(
            return_value=account
        ),
        "create_verification_challenge": Mock(
            return_value=challenge_id
        ),
        "get_verification_challenge": Mock(
            return_value=challenge
        ),
        "record_failed_attempt": Mock(return_value=True),
        "consume_verification_challenge": Mock(
            return_value=True
        ),
        "hash_password": Mock(return_value="new-hash"),
        "replace_password": Mock(),
        "enforce_rate_limit": Mock(),
        "send_password_reset_email": Mock()
    }

    for name, mock in mocks.items():

        monkeypatch.setattr(service, name, mock)

    return SimpleNamespace(
        user_id=user_id,
        challenge_id=challenge_id,
        challenge=challenge,
        engine=engine,
        connection=connection,
        **mocks
    )


def test_request_reset(context):

    service.request_password_reset(EMAIL)

    context.send_password_reset_email.assert_called_once_with(
        recipient=EMAIL,
        otp=OTP,
        challenge_id=context.challenge_id
    )

    context.enforce_rate_limit.assert_called_once_with(
        scope="verification_send_global",
        subject="all_users",
        max_requests=80,
        window_seconds=86400
    )


@pytest.mark.parametrize(
    "scenario",
    ["unknown_account", "cooldown"]
)
def test_no_email_sent(context, scenario):

    if scenario == "unknown_account":

        context.get_locked_reset_account.return_value = None

    else:

        context.create_verification_challenge.return_value = None

    service.request_password_reset(EMAIL)

    context.send_password_reset_email.assert_not_called()


def test_delivery_failure_is_not_exposed(context):

    context.send_password_reset_email.side_effect = (
        RuntimeError("Private provider information")
    )

    assert service.request_password_reset(EMAIL) is None


def test_successful_reset(context):

    assert service.complete_password_reset(
        EMAIL,
        OTP,
        PASSWORD
    ) is True

    context.consume_verification_challenge.assert_called_once_with(
        context.connection,
        context.challenge_id
    )

    context.replace_password.assert_called_once_with(
        context.connection,
        context.user_id,
        "new-hash"
    )

    context.engine.begin.return_value.__exit__ \
        .assert_called_once_with(None, None, None)


def test_wrong_otp(context):

    assert service.complete_password_reset(
        EMAIL,
        "654321",
        PASSWORD
    ) is False

    context.record_failed_attempt.assert_called_once()

    context.hash_password.assert_not_called()

    context.replace_password.assert_not_called()


@pytest.mark.parametrize(
    "scenario",
    ["missing", "consumed", "exhausted"]
)
def test_unusable_challenge(context, scenario):

    if scenario == "missing":

        context.get_verification_challenge.return_value = None

    elif scenario == "consumed":

        context.challenge.consumed_at = object()

    else:

        context.challenge.failed_attempts = 5

    assert service.complete_password_reset(
        EMAIL,
        OTP,
        PASSWORD
    ) is False

    context.replace_password.assert_not_called()


def test_expired_challenge(context):

    context.consume_verification_challenge.return_value = False

    assert service.complete_password_reset(
        EMAIL,
        OTP,
        PASSWORD
    ) is False

    context.hash_password.assert_not_called()

    context.replace_password.assert_not_called()


def test_reset_transaction_failure(context):

    context.replace_password.side_effect = SQLAlchemyError(
        "Private database information"
    )

    with pytest.raises(
        service.PasswordResetUnavailableError
    ) as error:

        service.complete_password_reset(
            EMAIL,
            OTP,
            PASSWORD
        )

    assert "Private" not in str(error.value)

    assert (
        context.engine.begin.return_value
        .__exit__.call_args.args[0]
        is SQLAlchemyError
    )


def test_password_repository():

    connection = Mock()

    connection.execute.return_value.rowcount = 1

    replace_password(
        connection,
        uuid4(),
        "new-hash"
    )

    assert connection.execute.call_count == 3

    statements = [
        str(call.args[0])
        for call in connection.execute.call_args_list
    ]

    assert "email_verified_at" in statements[0]

    assert "app_data.sessions" in statements[1]

    assert "revoked_at" in statements[1]

    assert "verification_challenges" in statements[2]


def test_password_repository_rejects_missing_user():

    connection = Mock()

    connection.execute.return_value.rowcount = 0

    with pytest.raises(RuntimeError):

        replace_password(
            connection,
            uuid4(),
            "new-hash"
        )

    assert connection.execute.call_count == 1


def test_password_reset_email(monkeypatch):

    from pydantic import SecretStr

    from app.services import email_service

    monkeypatch.setattr(
        email_service.settings,
        "RESEND_API_KEY",
        SecretStr("re_test_key")
    )

    monkeypatch.setattr(
        email_service.settings,
        "EMAIL_FROM",
        "QueryMind AI <onboarding@resend.dev>"
    )

    response = Mock()

    response.json.return_value = {
        "id": "test-message"
    }

    post = Mock(return_value=response)

    monkeypatch.setattr(
        email_service.httpx,
        "post",
        post
    )

    challenge_id = uuid4()

    result = email_service.send_password_reset_email(
        EMAIL,
        OTP,
        challenge_id
    )

    assert result == "test-message"

    payload = post.call_args.kwargs

    assert OTP in payload["json"]["html"]

    assert "Reset" in payload["json"]["subject"]

    assert payload["headers"]["Idempotency-Key"] == (
        f"querymind-password-reset-{challenge_id}"
    )
