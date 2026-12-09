from datetime import datetime, timedelta, timezone

from types import SimpleNamespace

from unittest.mock import Mock, MagicMock

from uuid import uuid4

import pytest

from sqlalchemy.exc import SQLAlchemyError

from app.services import email_verification_service as service

from app.security.otp_security import hash_otp


TEST_KEY = b"a" * 32

TEST_OTP = "123456"


@pytest.fixture
def context(monkeypatch):

    user_id = uuid4()

    challenge_id = uuid4()

    now = datetime.now(timezone.utc)

    connection = Mock()

    engine = MagicMock()

    engine.begin.return_value \
        .__enter__.return_value = connection

    account = SimpleNamespace(
        id=user_id,
        email="test@example.com",
        email_verified_at=None
    )

    challenge = SimpleNamespace(
        id=challenge_id,
        user_id=user_id,
        purpose=service.PURPOSE,
        otp_digest=hash_otp(
            TEST_OTP,
            challenge_id,
            service.PURPOSE,
            TEST_KEY
        ),
        failed_attempts=0,
        created_at=now,
        expires_at=now + timedelta(minutes=10),
        consumed_at=None
    )

    create_challenge = Mock(
        side_effect=lambda **kwargs: kwargs["challenge_id"]
    )

    get_account = Mock(return_value=account)

    get_challenge = Mock(return_value=challenge)

    record_attempt = Mock(return_value=True)

    consume = Mock(return_value=True)

    mark_verified = Mock(return_value=True)

    monkeypatch.setattr(
        service,
        "get_app_engine",
        Mock(return_value=engine)
    )

    monkeypatch.setattr(
        service,
        "get_otp_secret_key",
        Mock(return_value=TEST_KEY)
    )

    monkeypatch.setattr(
        service,
        "generate_otp",
        Mock(return_value=TEST_OTP)
    )

    monkeypatch.setattr(
        service,
        "get_locked_verification_account",
        get_account
    )

    monkeypatch.setattr(
        service,
        "create_verification_challenge",
        create_challenge
    )

    monkeypatch.setattr(
        service,
        "get_verification_challenge",
        get_challenge
    )

    monkeypatch.setattr(
        service,
        "record_failed_attempt",
        record_attempt
    )

    monkeypatch.setattr(
        service,
        "consume_verification_challenge",
        consume
    )

    monkeypatch.setattr(
        service,
        "mark_email_verified",
        mark_verified
    )

    return SimpleNamespace(
        user_id=user_id,
        challenge_id=challenge_id,
        engine=engine,
        connection=connection,
        account=account,
        challenge=challenge,
        get_account=get_account,
        create_challenge=create_challenge,
        get_challenge=get_challenge,
        record_attempt=record_attempt,
        consume=consume,
        mark_verified=mark_verified
    )


# OTP ISSUANCE TESTS

def test_issue_verification(context):

    result = service.issue_email_verification(
        context.user_id
    )

    assert result.email == context.account.email

    assert result.otp == TEST_OTP

    assert TEST_OTP not in repr(result)

    parameters = (
        context.create_challenge.call_args.kwargs
    )

    assert parameters["otp_digest"] == hash_otp(
        TEST_OTP,
        result.challenge_id,
        service.PURPOSE,
        TEST_KEY
    )


def test_issue_missing_account(context):

    context.get_account.return_value = None

    with pytest.raises(
        service.VerificationNotEligibleError
    ):

        service.issue_email_verification(
            context.user_id
        )

    context.create_challenge.assert_not_called()


def test_issue_already_verified(context):

    context.account.email_verified_at = (
        datetime.now(timezone.utc)
    )

    with pytest.raises(
        service.VerificationNotEligibleError
    ):

        service.issue_email_verification(
            context.user_id
        )

    context.create_challenge.assert_not_called()


def test_issue_resend_cooldown(context):

    context.create_challenge.side_effect = None

    context.create_challenge.return_value = None

    with pytest.raises(
        service.VerificationCooldownError
    ):

        service.issue_email_verification(
            context.user_id
        )


# OTP VERIFICATION TESTS

def test_correct_otp(context):

    result = service.verify_email(
        context.user_id,
        context.challenge_id,
        TEST_OTP
    )

    assert result is True

    context.consume.assert_called_once_with(
        context.connection,
        context.challenge_id
    )

    context.mark_verified.assert_called_once_with(
        context.connection,
        context.user_id
    )

    context.record_attempt.assert_not_called()


def test_wrong_otp(context):

    result = service.verify_email(
        context.user_id,
        context.challenge_id,
        "654321"
    )

    assert result is False

    context.record_attempt.assert_called_once_with(
        context.connection,
        context.challenge_id
    )

    context.consume.assert_not_called()

    context.mark_verified.assert_not_called()

    context.engine.begin.return_value \
        .__exit__.assert_called_once_with(
            None, None, None
        )


def test_invalid_format(context):

    assert service.verify_email(
        context.user_id,
        context.challenge_id,
        "abc"
    ) is False

    context.get_account.assert_not_called()


def test_invalid_challenge_id(context):

    assert service.verify_email(
        context.user_id,
        "invalid-id",
        TEST_OTP
    ) is False

    context.get_account.assert_not_called()


def test_missing_challenge(context):

    context.get_challenge.return_value = None

    assert service.verify_email(
        context.user_id,
        context.challenge_id,
        TEST_OTP
    ) is False

    context.consume.assert_not_called()


def test_replaced_challenge(context):

    assert service.verify_email(
        context.user_id,
        uuid4(),
        TEST_OTP
    ) is False

    context.consume.assert_not_called()

    context.record_attempt.assert_not_called()


def test_consumed_challenge(context):

    context.challenge.consumed_at = (
        datetime.now(timezone.utc)
    )

    assert service.verify_email(
        context.user_id,
        context.challenge_id,
        TEST_OTP
    ) is False

    context.consume.assert_not_called()


def test_attempt_limit(context):

    context.challenge.failed_attempts = 5

    assert service.verify_email(
        context.user_id,
        context.challenge_id,
        TEST_OTP
    ) is False

    context.consume.assert_not_called()

    context.record_attempt.assert_not_called()


def test_expired_or_unavailable_challenge(context):

    context.consume.return_value = False

    assert service.verify_email(
        context.user_id,
        context.challenge_id,
        TEST_OTP
    ) is False

    context.mark_verified.assert_not_called()


def test_verify_already_verified_account(context):

    context.account.email_verified_at = (
        datetime.now(timezone.utc)
    )

    assert service.verify_email(
        context.user_id,
        context.challenge_id,
        TEST_OTP
    ) is False

    context.consume.assert_not_called()


def test_account_update_failure(context):

    context.mark_verified.return_value = False

    with pytest.raises(
        service.VerificationUnavailableError
    ):

        service.verify_email(
            context.user_id,
            context.challenge_id,
            TEST_OTP
        )

    exit_arguments = (
        context.engine.begin.return_value
        .__exit__.call_args.args
    )

    assert exit_arguments[0] is RuntimeError


def test_database_failure(context):

    context.get_account.side_effect = SQLAlchemyError(
        "Private database details"
    )

    with pytest.raises(
        service.VerificationUnavailableError
    ) as error:

        service.verify_email(
            context.user_id,
            context.challenge_id,
            TEST_OTP
        )

    assert "Private database details" not in str(
        error.value
    )
